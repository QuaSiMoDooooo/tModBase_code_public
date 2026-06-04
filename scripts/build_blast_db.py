from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import text

PROJECT_ROOT = Path(os.getenv("TMODBASE_PROJECT_ROOT") or Path(__file__).resolve().parents[1]).resolve()
BACKEND_ROOT = PROJECT_ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.agent.service import (  # noqa: E402
    FASTA_EXTENSIONS,
    REFERENCE_ROOT,
    _columns_for_table,
    _iter_project_files,
    _normalize_sequence,
    _read_fasta,
    _sequence_columns,
)
from app.core.database import AsyncSessionLocal  # noqa: E402


BLAST_DIR = Path(os.getenv("TMODBASE_BLAST_DIR", str(PROJECT_ROOT / "runtime" / "agent" / "blast"))).resolve()
FASTA_PATH = Path(os.getenv("TMODBASE_BLAST_FASTA", str(BLAST_DIR / "tmodbase_trna.fa"))).resolve()
DB_PREFIX = Path(os.getenv("TMODBASE_BLAST_DB_PREFIX", str(BLAST_DIR / "tmodbase_trna"))).resolve()
META_PATH = Path(os.getenv("TMODBASE_BLAST_META", str(BLAST_DIR / "tmodbase_trna.meta.json"))).resolve()

SEQUENCE_TABLES = ["entity", "modomics", "hg38", "mm39", "sce", "ts"]


def _assert_project_path(path: Path) -> None:
    if PROJECT_ROOT not in path.parents and path != PROJECT_ROOT:
        raise SystemExit(f"Refusing to write outside project directory: {path}")


def _fasta_record(record_id: str, header: str, sequence: str) -> str:
    clean_id = re.sub(r"[^A-Za-z0-9_.:-]+", "_", record_id).strip("_")[:48] or "record"
    clean_header = re.sub(r"[\r\n\t]+", " ", header).strip() or "unnamed"
    clean_header = re.sub(r"\s+", " ", clean_header)
    seq = _normalize_sequence(sequence)
    wrapped = "\n".join(seq[idx: idx + 80] for idx in range(0, len(seq), 80))
    return f">{clean_id} {clean_header}\n{wrapped}\n"


async def _database_records() -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    async with AsyncSessionLocal() as session:
        for table in SEQUENCE_TABLES:
            try:
                columns = await _columns_for_table(session, table)
            except Exception:
                continue
            seq_cols = _sequence_columns(columns)
            if not seq_cols:
                continue
            names = [str(col.get("name") or "") for col in columns]
            selected = list(dict.fromkeys(["id", "name", "dataset", "species"] + seq_cols))
            selected = [name for name in selected if name in names]
            if not selected:
                continue
            sql = f"SELECT {', '.join(f'`{name}`' for name in selected)} FROM `{table}`"
            try:
                result = await session.execute(text(sql))
            except Exception:
                continue
            for row in result.fetchall():
                row_dict: dict[str, Any] = dict(row._mapping)
                row_id = row_dict.get("id") or row_dict.get("name") or len(records) + 1
                label_parts = [f"db:{table}", f"id:{row_id}"]
                for key in ["name", "dataset", "species"]:
                    value = row_dict.get(key)
                    if value:
                        label_parts.append(f"{key}:{str(value)[:80]}")
                for col in seq_cols:
                    seq = _normalize_sequence(row_dict.get(col))
                    if len(seq) < 8:
                        continue
                    records.append({
                        "header": "|".join(label_parts + [f"column:{col}"]),
                        "sequence": seq,
                        "source": "database",
                    })
    return records


def _reference_records() -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    for path in _iter_project_files([REFERENCE_ROOT], FASTA_EXTENSIONS, max_file_size=16_000_000):
        rel = path.relative_to(PROJECT_ROOT).as_posix()
        for record in _read_fasta(path):
            seq = _normalize_sequence(record.get("sequence"))
            if len(seq) < 8:
                continue
            records.append({
                "header": f"ref:{rel}|{record.get('header') or path.name}",
                "sequence": seq,
                "source": "reference",
            })
    return records


async def main() -> None:
    for path in [BLAST_DIR, FASTA_PATH, DB_PREFIX, META_PATH]:
        _assert_project_path(path)
    makeblastdb = shutil.which(os.getenv("TMODBASE_MAKEBLASTDB_BIN", "makeblastdb"))
    if not makeblastdb:
        raise SystemExit("makeblastdb was not found in PATH; install BLAST+ in the project conda environment.")

    BLAST_DIR.mkdir(parents=True, exist_ok=True)
    records = _reference_records()
    records.extend(await _database_records())
    dedup: dict[tuple[str, str], dict[str, str]] = {}
    for record in records:
        seq = _normalize_sequence(record.get("sequence"))
        header = str(record.get("header") or "record")
        if len(seq) >= 8:
            dedup[(header, seq)] = {"header": header, "sequence": seq, "source": str(record.get("source") or "")}
    records = list(dedup.values())
    if not records:
        raise SystemExit("No sequence records were found for BLAST database construction.")

    FASTA_PATH.write_text(
        "".join(_fasta_record(f"tmod_{idx:06d}", item["header"], item["sequence"]) for idx, item in enumerate(records, start=1)),
        encoding="utf-8",
    )
    cmd = [
        makeblastdb,
        "-in",
        str(FASTA_PATH),
        "-dbtype",
        "nucl",
        "-parse_seqids",
        "-out",
        str(DB_PREFIX),
        "-title",
        "tModBase local nucleotide sequence database",
    ]
    completed = subprocess.run(cmd, cwd=str(PROJECT_ROOT), capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        raise SystemExit(completed.stderr.strip() or f"makeblastdb exited with status {completed.returncode}")
    counts = {"database": 0, "reference": 0}
    for record in records:
        source = record.get("source") or "unknown"
        counts[source] = counts.get(source, 0) + 1
    META_PATH.write_text(
        json.dumps(
            {
                "created_at": datetime.now().isoformat(timespec="seconds"),
                "fasta": str(FASTA_PATH.relative_to(PROJECT_ROOT)),
                "db_prefix": str(DB_PREFIX.relative_to(PROJECT_ROOT)),
                "record_count": len(records),
                "source_counts": counts,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"record_count": len(records), "source_counts": counts, "db_prefix": str(DB_PREFIX)}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
