from __future__ import annotations

import asyncio
import difflib
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import time
import uuid
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import urlencode
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

from sqlalchemy import text

from app.core.database import AsyncSessionLocal


PROJECT_ROOT = Path(os.getenv("TMODBASE_PROJECT_ROOT") or Path(__file__).resolve().parents[3]).resolve()
DOC_SEARCH_ROOTS = [
    PROJECT_ROOT,
    PROJECT_ROOT / "backend",
    PROJECT_ROOT / "backend" / "www" / "reference",
    PROJECT_ROOT / "frontend",
    PROJECT_ROOT / "prompt",
]
REPO_SEARCH_ROOTS = [
    PROJECT_ROOT / "backend" / "app",
    PROJECT_ROOT / "frontend" / "src",
    PROJECT_ROOT / "scripts",
]
REFERENCE_ROOT = PROJECT_ROOT / "backend" / "www" / "reference"
TEXT_EXTENSIONS = {".py", ".ts", ".vue", ".js", ".md", ".sh", ".json", ".yml", ".yaml", ".sql", ".txt"}
DOC_EXTENSIONS = {".md", ".txt"}
FASTA_EXTENSIONS = {".fa", ".fasta", ".fas"}
EXCLUDED_SEARCH_DIRS = {".git", ".conda", "node_modules", "dist", "build", "runtime", "__pycache__", ".pytest_cache"}
BLAST_DIR = PROJECT_ROOT / "runtime" / "agent" / "blast"
DEFAULT_BLAST_DB_PREFIX = BLAST_DIR / "tmodbase_trna"

TABLE_ALLOWLIST = {
    "dataset_entry",
    "entity",
    "modification_entry",
    "enzyme",
    "publication",
    "modomics",
    "dataset_publication",
    "modification_enzyme",
    "trna_expression",
    "trna_de",
    "rmp",
    "rmp_de",
    "ts",
    "ts_modification",
    "position",
    "disease",
    "snp",
    "hg38",
    "mm39",
    "sce",
    "lcms",
}

TABLE_DISPLAY = {
    "dataset_entry": "datasets",
    "entity": "tRNA entities",
    "modification_entry": "modification catalog",
    "enzyme": "modification enzymes",
    "publication": "publications",
    "modomics": "MODOMICS records",
    "trna_expression": "tRNA expression",
    "trna_de": "tRNA differential expression",
    "rmp": "RMP profiles",
    "rmp_de": "RMP differential records",
    "ts": "tsRNA records",
    "ts_modification": "tsRNA modification records",
    "position": "position records",
    "disease": "disease associations",
    "snp": "variant records",
}

DOMAIN_TABLE_HINTS = {
    "dataset": ["dataset_entry", "entity"],
    "数据集": ["dataset_entry", "entity"],
    "trna": ["entity", "trna_expression", "trna_de"],
    "tRNA": ["entity", "trna_expression", "trna_de"],
    "modification": ["modification_entry", "modomics", "modification_enzyme"],
    "修饰": ["modification_entry", "modomics", "modification_enzyme"],
    "enzyme": ["enzyme", "modification_enzyme"],
    "酶": ["enzyme", "modification_enzyme"],
    "publication": ["publication", "dataset_publication"],
    "paper": ["publication", "dataset_publication"],
    "文献": ["publication", "dataset_publication"],
    "disease": ["disease"],
    "疾病": ["disease"],
    "snp": ["snp", "hg38", "mm39"],
    "variant": ["snp", "hg38", "mm39"],
    "position": ["position"],
    "位点": ["position"],
    "tsrna": ["ts", "ts_modification"],
}

DEFAULT_MODELS = ["tmodbase-local", "qwen3:32b", "deepseek-chat"]
_CHAT_SESSIONS: dict[str, dict[str, Any]] = {}
_SESSION_LOCK = asyncio.Lock()


@dataclass
class ToolResult:
    tool: str
    summary: str
    content: str
    data: dict[str, Any]


@dataclass
class RAGSnippet:
    kind: str
    name: str
    summary: str
    context: str
    evidence: str
    data: dict[str, Any]


@dataclass
class RAGResult:
    context: str
    evidence: str
    sources: list[dict[str, Any]]
    trace: list[dict[str, Any]]


@dataclass
class ConversationRoute:
    route: str
    reason: str
    source_text: str = ""
    transform_type: str = ""
    target_language: str = ""
    clarification_question: str = ""


def get_model_config() -> dict[str, Any]:
    provider = os.getenv("TMODBASE_AGENT_PROVIDER", "local").strip().lower() or "local"
    if provider not in {"local", "ollama", "deepseek"}:
        provider = "local"
    configured_ollama_models = _csv_env("TMODBASE_OLLAMA_MODELS", ["qwen3:32b", "gemma3:27b"])
    installed_ollama_models = _ollama_installed_models()
    if installed_ollama_models:
        ollama_models = [name for name in configured_ollama_models if name in installed_ollama_models]
    else:
        ollama_models = []
    deepseek_models = (
        _csv_env("TMODBASE_DEEPSEEK_MODELS", ["deepseek-v4-flash", "deepseek-v4-pro"])
        if os.getenv("TMODBASE_DEEPSEEK_API_KEY", "").strip()
        else []
    )
    local_models = ["tmodbase-local"]

    if provider == "ollama" and ollama_models:
        preferred = os.getenv("TMODBASE_OLLAMA_MODEL", ollama_models[0]).strip()
        active_model = preferred if preferred in ollama_models else ollama_models[0]
        available_models = ollama_models + deepseek_models
    elif provider == "deepseek" and deepseek_models:
        preferred = os.getenv("TMODBASE_DEEPSEEK_MODEL", deepseek_models[0]).strip()
        active_model = preferred if preferred in deepseek_models else deepseek_models[0]
        available_models = deepseek_models + ollama_models
    else:
        provider = "local"
        active_model = "tmodbase-local"
        available_models = ollama_models + deepseek_models + local_models

    model_options = list(dict.fromkeys(available_models or local_models))
    return {
        "active_provider": provider,
        "active_model": active_model,
        "model_options": model_options,
        "available_models": model_options,
        "ollama_models": ollama_models,
        "deepseek_models": deepseek_models,
    }


def get_ai_workflow_config(deep_review: bool = True) -> dict[str, Any]:
    request_deep_review = bool(deep_review)
    return {
        "workflow_enable": _bool_env("TMODBASE_AGENT_WORKFLOW_ENABLE", True),
        "request_deep_review": request_deep_review,
        "conversation_router_enable": _bool_env("TMODBASE_AGENT_CONVERSATION_ROUTER_ENABLE", True),
        "conversation_router_llm": _bool_env("TMODBASE_AGENT_CONVERSATION_ROUTER_LLM", False),
        "conversation_router_timeout": _float_env("TMODBASE_AGENT_CONVERSATION_ROUTER_TIMEOUT", 8.0),
        "router_confidence_threshold": _float_env("TMODBASE_AGENT_ROUTER_CONFIDENCE_THRESHOLD", 0.70),
        "tool_planner_llm": _bool_env("TMODBASE_AGENT_TOOL_PLANNER_LLM", True),
        "tool_planner_timeout": _float_env("TMODBASE_AGENT_TOOL_PLANNER_TIMEOUT", 45.0),
        "max_retrieval_rounds": _int_env("TMODBASE_AGENT_MAX_RETRIEVAL_ROUNDS", 2 if request_deep_review else 1),
        "max_tool_steps_per_round": _int_env("TMODBASE_AGENT_MAX_TOOL_STEPS_PER_ROUND", 4),
        "max_total_tool_steps": _int_env("TMODBASE_AGENT_MAX_TOTAL_TOOL_STEPS", 10 if request_deep_review else 4),
        "retrieval_judge_enable": _bool_env("TMODBASE_AGENT_RETRIEVAL_JUDGE_ENABLE", True),
        "retrieval_judge_llm": _bool_env("TMODBASE_AGENT_RETRIEVAL_JUDGE_LLM", False),
        "retrieval_judge_threshold": _float_env("TMODBASE_AGENT_RETRIEVAL_JUDGE_THRESHOLD", 0.80),
        "final_critic_enable": _bool_env("TMODBASE_AGENT_FINAL_CRITIC_ENABLE", True),
        "final_critic_llm": _bool_env("TMODBASE_AGENT_FINAL_CRITIC_LLM", False),
        "llm_synthesis": _bool_env("TMODBASE_AGENT_LLM_SYNTHESIS", True),
        "stop_on_no_new_evidence": _bool_env("TMODBASE_AGENT_STOP_ON_NO_NEW_EVIDENCE", True),
        "stop_on_repeated_plan": _bool_env("TMODBASE_AGENT_STOP_ON_REPEATED_PLAN", True),
        "allow_table_deepen": _bool_env("TMODBASE_AGENT_ALLOW_TABLE_DEEPEN", True),
        "allow_pubmed_deepen": _bool_env("TMODBASE_AGENT_ALLOW_PUBMED_DEEPEN", True),
        "pubmed_router_enable": _bool_env("TMODBASE_PUBMED_ROUTER_ENABLE", True),
        "pubmed_router_timeout": _float_env("TMODBASE_PUBMED_ROUTER_TIMEOUT", 10.0),
        "pmid_extractor_enable": _bool_env("TMODBASE_PMID_EXTRACTOR_ENABLE", True),
        "pmid_extractor_timeout": _float_env("TMODBASE_PMID_EXTRACTOR_TIMEOUT", 10.0),
        "allow_doc_deepen": _bool_env("TMODBASE_AGENT_ALLOW_DOC_DEEPEN", True),
        "allow_repo_deepen": _bool_env("TMODBASE_AGENT_ALLOW_REPO_DEEPEN", True),
        "allow_sequence_deepen": _bool_env("TMODBASE_AGENT_ALLOW_SEQUENCE_DEEPEN", True),
    }


def get_rag_config() -> dict[str, Any]:
    index_path = Path(
        os.getenv(
            "TMODBASE_RAG_EMBED_INDEX",
            str(PROJECT_ROOT / "runtime" / "agent" / "index" / "tmodbase_embeddings.jsonl"),
        )
    )
    return {
        "enable": _bool_env("TMODBASE_RAG_ENABLE", True),
        "max_results": _int_env("TMODBASE_RAG_MAX_RESULTS", 8),
        "per_table": _int_env("TMODBASE_RAG_PER_TABLE", 3),
        "max_field_len": _int_env("TMODBASE_RAG_MAX_FIELD_LEN", 180),
        "query_expand": _bool_env("TMODBASE_RAG_QUERY_EXPAND", True),
        "semantic_enable": _bool_env("TMODBASE_RAG_SEMANTIC_ENABLE", False),
        "semantic_auto_build": _bool_env("TMODBASE_RAG_SEMANTIC_AUTO_BUILD", False),
        "embedding_model": os.getenv("TMODBASE_RAG_EMBED_MODEL", "nomic-embed-text:latest").strip(),
        "embedding_index": index_path,
        "embedding_rows_per_table": _int_env("TMODBASE_RAG_EMBED_ROWS_PER_TABLE", 40),
        "embedding_docs_max_chunks": _int_env("TMODBASE_RAG_EMBED_DOC_CHUNKS", 80),
        "embedding_chunk_size": _int_env("TMODBASE_RAG_EMBED_CHUNK_SIZE", 900),
        "embedding_chunk_overlap": _int_env("TMODBASE_RAG_EMBED_CHUNK_OVERLAP", 120),
        "embedding_timeout": _float_env("TMODBASE_RAG_EMBED_TIMEOUT", 60.0),
    }


def _ollama_installed_models() -> list[str]:
    base = os.getenv("TMODBASE_OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    timeout = float(os.getenv("TMODBASE_AGENT_MODEL_CHECK_TIMEOUT", "2"))
    req = urllib.request.Request(f"{base}/api/tags", method="GET")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return []
    names = []
    for item in data.get("models") or []:
        name = str(item.get("name") or "").strip()
        if name:
            names.append(name)
    return names


async def open_session() -> str:
    chat_id = uuid.uuid4().hex
    async with _SESSION_LOCK:
        _CHAT_SESSIONS[chat_id] = {"messages": [], "updated_at": time.time()}
    return chat_id


async def ensure_session(chat_id: str) -> dict[str, Any]:
    async with _SESSION_LOCK:
        session = _CHAT_SESSIONS.setdefault(chat_id, {"messages": [], "updated_at": time.time()})
        session["updated_at"] = time.time()
        return session


async def replace_history(chat_id: str, history: list[dict[str, str]], max_messages: int = 20) -> None:
    clean = []
    for item in history or []:
        role = str(item.get("role") or "").strip().lower()
        if role in {"bot", "assistant", "model"}:
            role = "assistant"
        elif role in {"user", "human"}:
            role = "user"
        else:
            continue
        content = str(item.get("content") or "").strip()
        if content:
            clean.append({"role": role, "content": content})
    async with _SESSION_LOCK:
        session = _CHAT_SESSIONS.setdefault(chat_id, {"messages": [], "updated_at": time.time()})
        session["messages"] = clean[-max_messages:]
        session["updated_at"] = time.time()


async def append_message(chat_id: str, role: str, content: str, max_messages: int = 20) -> None:
    content = str(content or "").strip()
    if not content:
        return
    async with _SESSION_LOCK:
        session = _CHAT_SESSIONS.setdefault(chat_id, {"messages": [], "updated_at": time.time()})
        session["messages"].append({"role": role, "content": content})
        session["messages"] = session["messages"][-max_messages:]
        session["updated_at"] = time.time()


async def build_title(messages: list[dict[str, Any]]) -> str:
    for item in messages or []:
        text_value = str(item.get("content") or item.get("text") or "").strip()
        if text_value:
            text_value = re.sub(r"\s+", " ", text_value)
            return text_value[:38] + ("..." if len(text_value) > 38 else "")
    return "New chat"


def route_conversation_request(question: str, history: list[dict[str, Any]] | None = None, deep_review: bool = True) -> ConversationRoute:
    q = str(question or "").strip()
    history = history or []
    workflow = get_ai_workflow_config(deep_review=deep_review)
    transform = _detect_history_transform_request(q, history)
    if transform:
        return ConversationRoute(
            route="history_transform",
            reason="history_transform_request",
            source_text=transform.get("source_text", ""),
            transform_type=transform.get("transform_type", "rewrite"),
            target_language=transform.get("target_language", ""),
        )
    if _looks_like_ambiguous_history_reference(q):
        return ConversationRoute(
            route="clarify",
            reason="ambiguous_history_reference",
            clarification_question=_default_clarification_question(q),
        )
    if workflow.get("conversation_router_enable") and workflow.get("conversation_router_llm"):
        routed = _route_conversation_with_llm(q, history, workflow)
        if routed:
            if routed.route == "direct_answer" and _requires_database_evidence(q, deep_review=deep_review):
                return ConversationRoute(route="knowledge_retrieval", reason="deterministic_evidence_override")
            return routed
    if _requires_database_evidence(q, deep_review=deep_review):
        return ConversationRoute(route="knowledge_retrieval", reason="database_evidence_required")
    return ConversationRoute(route="direct_answer", reason="conversation_only")


async def answer_direct(question: str, history: list[dict[str, Any]], model: str = "") -> str:
    provider = _provider_for_model(model)
    if provider in {"ollama", "deepseek"} and os.getenv("TMODBASE_AGENT_DIRECT_LLM", "1").strip().lower() in {"1", "true", "yes"}:
        lang = _detect_language(question)
        intent = classify_intent(question)
        messages = _direct_answer_messages(question, history, lang=lang, intent=intent)
        try:
            reply = await asyncio.to_thread(
                _call_llm_once,
                provider,
                model,
                messages,
                _float_env("TMODBASE_AGENT_DIRECT_TIMEOUT", 30.0),
            )
            if reply.strip():
                return reply.strip()
        except Exception:
            pass
    return (
        "当前模型服务暂时无法生成回答。请确认 Ollama/DeepSeek 服务可用，或稍后重试。"
    )


async def stream_direct_answer(question: str, history: list[dict[str, Any]], model: str = ""):
    provider = _provider_for_model(model)
    if provider in {"ollama", "deepseek"} and os.getenv("TMODBASE_AGENT_DIRECT_LLM", "1").strip().lower() in {"1", "true", "yes"}:
        lang = _detect_language(question)
        intent = classify_intent(question)
        messages = _direct_answer_messages(question, history, lang=lang, intent=intent)
        emitted = False
        try:
            async for chunk in _stream_llm_response(
                provider,
                model,
                messages,
                timeout=_float_env("TMODBASE_AGENT_DIRECT_TIMEOUT", 30.0),
            ):
                if chunk:
                    emitted = True
                    yield chunk
            if emitted:
                return
        except Exception:
            pass
    yield "当前模型服务暂时无法生成回答。请确认 Ollama/DeepSeek 服务可用，或稍后重试。"


def _direct_answer_messages(question: str, history: list[dict[str, Any]], lang: str = "", intent: str = "") -> list[dict[str, str]]:
    lang = lang or _detect_language(question)
    intent = intent or classify_intent(question)
    messages = [
        {"role": "system", "content": _system_prompt()},
        {"role": "system", "content": _direct_answer_prompt(lang)},
        {"role": "system", "content": style_prompt_for_intent(intent, lang)},
    ]
    messages.extend(_trim_history(history, 6))
    messages.append({"role": "user", "content": question})
    return messages


async def transform_history_answer(route: ConversationRoute, model: str = "") -> str:
    source = str(route.source_text or "").strip()
    if not source:
        return route.clarification_question or _default_clarification_question("")
    provider = _provider_for_model(model)
    if provider in {"ollama", "deepseek"} and os.getenv("TMODBASE_AGENT_DIRECT_LLM", "0").strip().lower() in {"1", "true", "yes"}:
        instruction = _history_transform_instruction(route)
        messages = [
            {"role": "system", "content": _direct_answer_system_prompt()},
            {"role": "user", "content": f"{instruction}\n\nSource text:\n{source}"},
        ]
        try:
            reply = await asyncio.to_thread(_call_llm_once, provider, model, messages)
            if reply.strip():
                return reply.strip()
        except Exception:
            pass
    if route.transform_type == "summarize":
        return _shorten(source, 420)
    return source


async def plan_and_execute_workflow(question: str, deep_review: bool = True) -> tuple[list[ToolResult], list[dict[str, Any]]]:
    workflow = get_ai_workflow_config(deep_review=deep_review)
    max_rounds = max(1, int(workflow.get("max_retrieval_rounds") or 1))
    max_total_steps = max(1, int(workflow.get("max_total_tool_steps") or 1))
    per_round_steps = max(1, int(workflow.get("max_tool_steps_per_round") or 1))
    judge_threshold = float(workflow.get("retrieval_judge_threshold") or 0.8)
    tools: list[ToolResult] = []
    events: list[dict[str, Any]] = []
    seen = set()
    next_plan: list[tuple[str, dict[str, Any]]] | None = None
    last_signature = ""

    rag_result = await rag_retrieve(question)
    if rag_result.context or rag_result.evidence:
        tools.append(ToolResult(
            "rag_retrieve",
            f"Initial RAG retrieval returned {len(rag_result.sources)} sources.",
            rag_result.context,
            {
                "evidence": rag_result.evidence,
                "sources": rag_result.sources,
                "trace": rag_result.trace,
            },
        ))
        events.append({
            "type": "tool",
            "tool": "rag_retrieve",
            "summary": f"Initial RAG retrieval returned {len(rag_result.sources)} sources.",
        })

    for round_number in range(1, max_rounds + 1):
        if len(tools) >= max_total_steps:
            events.append({
                "type": "status",
                "status": "Retrieval limit reached",
                "detail": "The workflow reached the configured tool-step limit and will answer with current evidence.",
            })
            break
        budget = min(per_round_steps, max_total_steps - len(tools))
        if next_plan is not None:
            plan = next_plan
        else:
            llm_plan = _plan_tools_with_llm(question, tools, workflow, budget)
            plan = _augment_plan_with_heuristics(llm_plan, question, deep_review=deep_review, max_steps=budget)
        plan = _filter_plan_for_workflow(plan, workflow, budget)
        signature = _plan_signature(plan)
        if round_number > 1 and workflow.get("stop_on_repeated_plan") and signature and signature == last_signature:
            events.append({
                "type": "status",
                "status": "Stopping retrieval",
                "detail": "The next retrieval plan repeated the previous one, so the assistant will finalize with current evidence.",
            })
            break
        last_signature = signature

        before_count = len(tools)
        for name, params in plan:
            key = json.dumps({"name": name, "params": params}, sort_keys=True, ensure_ascii=False)
            if key in seen:
                continue
            seen.add(key)
            try:
                result = await execute_tool(name, params)
            except Exception as exc:
                result = ToolResult(name, f"{name} failed: {exc}", "", {"error": str(exc)})
            if result.summary or result.content:
                tools.append(result)
                events.append({"type": "tool", "tool": result.tool, "summary": result.summary})
            if len(tools) >= max_total_steps:
                break

        await _pubmed_evidence_gate(question, tools, workflow, seen, events, max_total_steps)

        if not workflow.get("workflow_enable") or not deep_review:
            break
        if round_number >= max_rounds:
            break
        if workflow.get("stop_on_no_new_evidence") and len(tools) == before_count:
            events.append({
                "type": "status",
                "status": "Stopping retrieval",
                "detail": "The last retrieval pass did not add new evidence.",
            })
            break
        if not workflow.get("retrieval_judge_enable"):
            break

        judge = judge_retrieval(question, tools, workflow)
        events.append(_judge_event_payload(judge, judge_threshold))
        enough = bool(judge.get("enough"))
        coverage = judge.get("coverage_score")
        if coverage is not None:
            enough = enough or float(coverage) >= judge_threshold
        if enough or judge.get("stop"):
            break
        next_plan = _filter_plan_for_workflow(judge.get("tool_calls") or [], workflow, budget)
        if not next_plan:
            break
    return tools, events


async def plan_and_execute(question: str, deep_review: bool = True) -> list[ToolResult]:
    plan = _heuristic_plan(question, deep_review=deep_review)
    results = []
    for name, params in plan:
        try:
            result = await execute_tool(name, params)
        except Exception as exc:
            result = ToolResult(name, f"{name} failed: {exc}", "", {"error": str(exc)})
        if result.summary or result.content:
            results.append(result)
    return results


async def _pubmed_evidence_gate(
    question: str,
    tools: list[ToolResult],
    workflow: dict[str, Any],
    seen: set[str],
    events: list[dict[str, Any]],
    max_total_steps: int,
) -> None:
    if not workflow.get("allow_pubmed_deepen", True) or not _bool_env("TMODBASE_PUBMED_ENABLE", True):
        return
    if len(tools) >= max_total_steps:
        return
    q = str(question or "").strip()
    needs_pubmed = _looks_like_pubmed_question(q)
    explicit_pmids = _normalize_pmids(q)
    has_search = any(tool.tool == "pubmed_search" for tool in tools)
    has_fetch = any(tool.tool == "pubmed_fetch" for tool in tools)

    if explicit_pmids and not has_fetch:
        await _execute_pubmed_gate_tool(
            "pubmed_fetch",
            {"pmids": explicit_pmids[:5]},
            tools,
            seen,
            events,
            max_total_steps,
            "Fetching PubMed abstracts",
            "The question contains PMID candidates, so the assistant fetches their abstracts before synthesis.",
        )
        has_fetch = any(tool.tool == "pubmed_fetch" for tool in tools)

    if needs_pubmed and not has_search and len(tools) < max_total_steps:
        query = _build_pubmed_query(q)
        if query:
            await _execute_pubmed_gate_tool(
                "pubmed_search",
                {"query": query, "limit": _int_env("TMODBASE_PUBMED_RETMAX", 8), "sort": "date"},
                tools,
                seen,
                events,
                max_total_steps,
                "Searching PubMed",
                "The request has literature intent, so the assistant runs a PubMed-specific search step.",
            )

    if len(tools) >= max_total_steps or has_fetch:
        return

    candidate_pmids = _extract_candidate_pmids_by_model(q, tools, workflow)
    if not candidate_pmids:
        return
    decision = _pubmed_router_decision(q, candidate_pmids, tools, workflow)
    fetch_pmids = decision.get("pmids") or []
    if not fetch_pmids and needs_pubmed:
        fetch_pmids = candidate_pmids[:5]
    fetch_pmids = [pmid for pmid in fetch_pmids if pmid in set(candidate_pmids)]
    if decision.get("need_pubmed") or (needs_pubmed and fetch_pmids):
        await _execute_pubmed_gate_tool(
            "pubmed_fetch",
            {"pmids": fetch_pmids[:5]},
            tools,
            seen,
            events,
            max_total_steps,
            "Fetching PubMed abstracts",
            "Candidate PMIDs were found in the evidence, so the assistant fetches abstract-level literature evidence.",
        )


async def _execute_pubmed_gate_tool(
    name: str,
    params: dict[str, Any],
    tools: list[ToolResult],
    seen: set[str],
    events: list[dict[str, Any]],
    max_total_steps: int,
    status: str,
    detail: str,
) -> None:
    if len(tools) >= max_total_steps:
        return
    key = json.dumps({"name": name, "params": params}, sort_keys=True, ensure_ascii=False)
    if key in seen:
        return
    seen.add(key)
    events.append({"type": "status", "status": status, "detail": detail})
    try:
        result = await execute_tool(name, params)
    except Exception as exc:
        result = ToolResult(name, f"{name} failed: {exc}", "", {"error": str(exc)})
    if result.summary or result.content:
        tools.append(result)
        events.append({"type": "tool", "tool": result.tool, "summary": result.summary})


async def execute_tool(name: str, params: dict[str, Any]) -> ToolResult:
    params = params or {}
    if name == "current_time":
        return _current_time_tool(params)
    if name == "database_overview":
        return await _database_overview_tool()
    if name == "tables_list":
        return await _tables_list_tool()
    if name == "table_info":
        return await _table_info_tool(str(params.get("table") or ""))
    if name == "table_rows":
        return await _table_rows_tool(
            str(params.get("table") or ""),
            query=str(params.get("query") or ""),
            limit=int(params.get("limit") or 5),
        )
    if name == "tmod_search":
        return await _tmod_search_tool(str(params.get("query") or ""), params.get("tables") or [], int(params.get("limit") or 4))
    if name == "pubmed_search":
        return await _pubmed_search_tool(params)
    if name == "pubmed_fetch":
        return await _pubmed_fetch_tool(params)
    if name == "docs_list":
        return _docs_list_tool()
    if name == "docs_search":
        return _docs_search_tool(str(params.get("query") or ""), int(params.get("limit") or 6))
    if name == "doc_get":
        return _doc_get_tool(str(params.get("path") or ""))
    if name == "repo_search":
        return _repo_search_tool(str(params.get("query") or ""), int(params.get("limit") or 8))
    if name == "repo_file":
        return _repo_file_tool(str(params.get("path") or ""))
    if name in {"sequence_search", "search_alignment"}:
        return await _sequence_search_tool(str(params.get("sequence") or params.get("query") or ""), int(params.get("limit") or 8))
    if name == "site_map":
        return _site_map_tool()
    if name == "api_reference":
        return _api_reference_tool()
    return ToolResult(name, f"Unknown tool: {name}", "", {"error": "unknown tool"})


async def answer_with_context(question: str, history: list[dict[str, Any]], tools: list[ToolResult], model: str = "") -> str:
    context = _compose_llm_evidence_context(tools)
    provider = _provider_for_model(model)
    if provider in {"ollama", "deepseek"} and os.getenv("TMODBASE_AGENT_LLM_SYNTHESIS", "1").strip().lower() in {"1", "true", "yes"}:
        messages = _context_answer_messages(question, history, context)
        try:
            reply = await asyncio.to_thread(
                _call_llm_once,
                provider,
                model,
                messages,
                _float_env("TMODBASE_AGENT_SYNTHESIS_TIMEOUT", 60.0),
            )
            if reply.strip():
                return reply.strip()
        except Exception:
            pass
    if tools:
        return "当前已完成证据检索，但模型服务暂时无法完成最终自然语言合成。请确认模型服务可用，或稍后重试。"
    return "当前模型服务暂时无法生成回答。请确认模型服务可用，或稍后重试。"


async def stream_answer_with_context(question: str, history: list[dict[str, Any]], tools: list[ToolResult], model: str = ""):
    context = _compose_llm_evidence_context(tools)
    provider = _provider_for_model(model)
    if provider in {"ollama", "deepseek"} and os.getenv("TMODBASE_AGENT_LLM_SYNTHESIS", "1").strip().lower() in {"1", "true", "yes"}:
        messages = _context_answer_messages(question, history, context)
        emitted = False
        try:
            async for chunk in _stream_llm_response(
                provider,
                model,
                messages,
                timeout=_float_env("TMODBASE_AGENT_SYNTHESIS_TIMEOUT", 60.0),
            ):
                if chunk:
                    emitted = True
                    yield chunk
            if emitted:
                return
        except Exception:
            pass
    if tools:
        yield "当前已完成证据检索，但模型服务暂时无法完成最终自然语言合成。请确认模型服务可用，或稍后重试。"
    else:
        yield "当前模型服务暂时无法生成回答。请确认模型服务可用，或稍后重试。"


def _context_answer_messages(question: str, history: list[dict[str, Any]], context: str) -> list[dict[str, str]]:
    messages = [
        {"role": "system", "content": _system_prompt()},
        {"role": "system", "content": "Evidence:\n" + (context or "None")},
        {"role": "system", "content": _answer_prompt()},
        {"role": "system", "content": style_prompt_for_intent(classify_intent(question), _detect_language(question))},
    ]
    messages.extend(_trim_history(history, 8))
    messages.append({"role": "user", "content": question})
    return messages


async def finalize_answer(question: str, history: list[dict[str, Any]], tools: list[ToolResult], model: str = "", deep_review: bool = True) -> tuple[str, list[dict[str, Any]]]:
    workflow = get_ai_workflow_config(deep_review=deep_review)
    events: list[dict[str, Any]] = []
    draft = await answer_with_context(question, history, tools, model=model)
    if draft:
        events.append(_draft_preview_event(draft, "Draft answer preview"))
    draft, _, review_events = await review_answer_with_final_critic(
        question,
        history,
        draft,
        tools,
        workflow,
        model=model,
    )
    events.extend(review_events)
    return draft, events


async def review_answer_with_final_critic(
    question: str,
    history: list[dict[str, Any]],
    answer: str,
    tools: list[ToolResult],
    workflow: dict[str, Any] | None = None,
    model: str = "",
) -> tuple[str, list[ToolResult], list[dict[str, Any]]]:
    workflow = workflow or get_ai_workflow_config(deep_review=True)
    events: list[dict[str, Any]] = []
    if not workflow.get("final_critic_enable"):
        return answer, tools, events

    events.append({
        "type": "status",
        "status": "Reviewing answer",
        "detail": "Checking whether the final answer is supported by the retrieved evidence.",
    })
    critic = critique_answer(question, answer, tools, workflow)
    verdict = str(critic.get("verdict") or "").strip().lower()

    if verdict == "need_more_evidence":
        answer, tools, extra_events = await _collect_final_critic_evidence(
            question,
            history,
            answer,
            tools,
            workflow,
            critic,
            model=model,
        )
        events.extend(extra_events)
        events.append({
            "type": "status",
            "status": "Reviewing answer",
            "detail": "Rechecking the regenerated answer against the expanded evidence.",
        })
        critic = critique_answer(question, answer, tools, workflow)
        verdict = str(critic.get("verdict") or "").strip().lower()

    if verdict == "revise" and critic.get("revised_answer"):
        revised = str(critic.get("revised_answer") or "").strip()
        if revised:
            answer = revised
            events.append(_draft_preview_event(answer, "Revised answer preview"))

    return answer, tools, events


async def _collect_final_critic_evidence(
    question: str,
    history: list[dict[str, Any]],
    answer: str,
    tools: list[ToolResult],
    workflow: dict[str, Any],
    critic: dict[str, Any],
    model: str = "",
) -> tuple[str, list[ToolResult], list[dict[str, Any]]]:
    events: list[dict[str, Any]] = []
    remaining = max(0, int(workflow.get("max_total_tool_steps") or 1) - len(tools))
    if remaining <= 0:
        return answer, tools, events

    requested = critic.get("tool_calls") or []
    if not requested:
        return answer, tools, events

    budget = min(max(1, int(workflow.get("max_tool_steps_per_round") or 1)), remaining)
    plan = _filter_plan_for_workflow(_sanitize_tool_plan(requested, budget), workflow, budget)
    if not plan:
        return answer, tools, events

    events.append({
        "type": "status",
        "status": "Collecting final evidence",
        "detail": "The final critic requested one more targeted retrieval pass before delivery.",
    })

    seen = _tool_seen_signatures(tools)
    before_count = len(tools)
    for name, params in plan:
        key = json.dumps({"name": name, "params": params}, sort_keys=True, ensure_ascii=False)
        if key in seen:
            continue
        seen.add(key)
        try:
            result = await execute_tool(name, params)
        except Exception as exc:
            result = ToolResult(name, f"{name} failed: {exc}", "", {"error": str(exc)})
        if result.summary or result.content:
            tools.append(result)
            events.append({"type": "tool", "tool": result.tool, "summary": result.summary})
        if len(tools) >= int(workflow.get("max_total_tool_steps") or 1):
            break

    await _pubmed_evidence_gate(
        question,
        tools,
        workflow,
        seen,
        events,
        int(workflow.get("max_total_tool_steps") or 1),
    )

    if len(tools) == before_count:
        return answer, tools, events

    events.append({
        "type": "status",
        "status": "Regenerating final answer",
        "detail": "Rebuilding the answer after the final critic requested extra evidence.",
    })
    regenerated = await answer_with_context(question, history, tools, model=model)
    if regenerated.strip():
        answer = regenerated.strip()
        events.append(_draft_preview_event(answer, "Updated draft after final evidence"))
    return answer, tools, events


def _tool_seen_signatures(tools: list[ToolResult]) -> set[str]:
    seen: set[str] = set()
    for tool in tools:
        params = (tool.data or {}).get("params")
        if isinstance(params, dict):
            seen.add(json.dumps({"name": tool.tool, "params": params}, sort_keys=True, ensure_ascii=False))
    return seen


def evidence_text(tools: list[ToolResult]) -> str:
    if not tools:
        return "No database tools were executed."
    lines = []
    for item in tools:
        if item.tool == "rag_retrieve" and item.data.get("evidence"):
            lines.append(f"Tool `{item.tool}` - {item.summary}\n{item.data.get('evidence')}")
        else:
            lines.append(f"Tool `{item.tool}` - {item.summary}")
    return "\n".join(lines)


def non_retrieval_evidence_text(route_name: str) -> str:
    route = str(route_name or "").strip() or "direct_answer"
    return (
        "No database retrieval was used.\n"
        f"- Route: {route}\n"
        "- Basis: handled as a conversation-level request before database tools were planned."
    )


def _heuristic_plan(question: str, deep_review: bool) -> list[tuple[str, dict[str, Any]]]:
    q = str(question or "").strip()
    plan: list[tuple[str, dict[str, Any]]] = []
    clean_query = _clean_search_query(q)
    pubmed_question = _looks_like_pubmed_question(q)
    docs_question = _looks_like_docs_question(q)
    repo_question = _looks_like_repo_question(q)
    sequence = _extract_sequence_query(q)
    should_search_tables = _looks_like_tmodbase_data_question(q) and not bool(sequence)
    if pubmed_question:
        pmids = _normalize_pmids(q)
        if pmids:
            plan.append(("pubmed_fetch", {"pmids": pmids[:5]}))
        query = _build_pubmed_query(q)
        if query:
            plan.append(("pubmed_search", {"query": query, "limit": 8 if deep_review else 4, "sort": "date"}))
    broad_query = clean_query if len(clean_query) >= 3 else q
    if docs_question:
        plan.append(("docs_search", {"query": broad_query or q, "limit": 6 if deep_review else 4}))
    if repo_question:
        plan.append(("repo_search", {"query": broad_query or q, "limit": 8 if deep_review else 5}))
    if sequence:
        plan.append(("sequence_search", {"sequence": sequence, "limit": 8 if deep_review else 5}))
    if _looks_like_time_question(q):
        plan.append(("current_time", {}))
    explicit_table = _extract_table_name(q)
    schema_question = _looks_like_schema_question(q)
    if should_search_tables and not explicit_table and re.search(r"有哪些表|表有哪些|list tables|tables list|数据库结构|schema|架构|overview|概览|统计", q, re.I):
        plan.append(("database_overview", {}))
    if explicit_table:
        plan.append(("table_info", {"table": explicit_table}))
        if not schema_question:
            plan.append(("table_rows", {"table": explicit_table, "query": clean_query, "limit": 5}))
    tables = _tables_for_question(q)
    if should_search_tables and not explicit_table and not schema_question:
        plan.append(("tmod_search", {"query": clean_query, "tables": tables, "limit": 5 if deep_review else 3}))
    if should_search_tables and deep_review and not explicit_table and not any(name == "database_overview" for name, _ in plan):
        for table in tables[:2]:
            plan.append(("table_info", {"table": table}))
    if not plan:
        plan.append(("database_overview", {}))
    deduped = []
    seen = set()
    for name, params in plan:
        key = json.dumps({"name": name, "params": params}, sort_keys=True, ensure_ascii=False)
        if key not in seen:
            seen.add(key)
            deduped.append((name, params))
    return deduped[:8]


def _plan_tools_with_llm(
    question: str,
    existing_tools: list[ToolResult],
    workflow: dict[str, Any],
    max_steps: int,
) -> list[tuple[str, dict[str, Any]]]:
    if not workflow.get("tool_planner_llm"):
        return []
    cfg = get_model_config()
    model = str(cfg.get("active_model") or "").strip()
    provider = _provider_for_model(model)
    if provider not in {"ollama", "deepseek"}:
        return []
    context = _planner_context(existing_tools)
    messages = [{"role": "system", "content": _tool_plan_prompt(max_steps)}]
    if context:
        messages.append({"role": "system", "content": "Existing evidence from earlier retrieval steps:\n" + context})
    messages.append({"role": "user", "content": str(question or "")})
    try:
        reply = _call_llm_once(provider, model, messages, timeout=float(workflow.get("tool_planner_timeout") or 45.0))
    except Exception:
        return []
    return _sanitize_tool_plan(_parse_tool_plan(reply), max_steps)


def _tool_plan_prompt(max_steps: int) -> str:
    tools = "\n".join([
        "- database_overview {}: row counts for core tModBase tables.",
        "- tables_list {}: list queryable tables.",
        "- table_info {\"table\":\"...\"}: schema and row count for one table.",
        "- table_rows {\"table\":\"...\",\"query\":\"...\",\"limit\":5}: sample rows from one table.",
        "- tmod_search {\"query\":\"...\",\"tables\":[...],\"limit\":5}: keyword search across selected tModBase tables.",
        "- pubmed_search {\"query\":\"...\",\"limit\":8,\"sort\":\"date\"}: search PubMed metadata.",
        "- pubmed_fetch {\"pmids\":[\"...\"]}: fetch PubMed abstracts by PMID.",
        "- docs_search {\"query\":\"...\",\"limit\":6}: search project documentation.",
        "- doc_get {\"path\":\"...\"}: fetch one project documentation file.",
        "- repo_search {\"query\":\"...\",\"limit\":8}: search tModBase source code.",
        "- repo_file {\"path\":\"...\"}: fetch one project source file.",
        "- sequence_search {\"sequence\":\"...\",\"limit\":8}: search sequence-like data.",
        "- site_map {}: summarize tModBase site routes.",
        "- api_reference {}: summarize API/chat endpoints.",
        "- current_time {}: answer current date/time questions.",
    ])
    tables = ", ".join(sorted(TABLE_ALLOWLIST))
    return (
        "You are the tool planner for the tModBase AI assistant.\n"
        "Your job is to choose the smallest safe tool plan needed to answer the latest user question.\n"
        "Return JSON only, with this schema:\n"
        "{\"tool_calls\":[{\"tool\":\"...\",\"params\":{...}}]}\n"
        f"Use at most {max_steps} tool calls.\n\n"
        "Available tools:\n"
        f"{tools}\n\n"
        "Allowed table names:\n"
        f"{tables}\n\n"
        "Planning rules:\n"
        "- For tModBase data questions, prefer tmod_search plus table_info for the most relevant tables.\n"
        "- For explicit table/schema questions, use table_info and optionally table_rows for examples.\n"
        "- For modification questions, prefer modification_entry, modification_enzyme, modomics, position, ts_modification, enzyme.\n"
        "- For dataset questions, prefer dataset_entry and entity.\n"
        "- For tRNA expression/differential expression questions, prefer entity, trna_expression, trna_de.\n"
        "- For source-code or implementation questions, use repo_search/repo_file, not database tools.\n"
        "- For documentation/API/how-to questions, use docs_search/site_map/api_reference.\n"
        "- For PubMed/literature/latest-paper questions, use pubmed_search first; use pubmed_fetch when PMIDs are known or abstracts are requested.\n"
        "- For sequence/alignment/BLAST-like questions, use sequence_search.\n"
        "- Never invent table names, SQL, file paths, PMIDs, or tool names.\n"
        "- Do not answer the user; only return the JSON tool plan."
    )


def _planner_context(tools: list[ToolResult], max_chars: int = 1800) -> str:
    if not tools:
        return ""
    lines = []
    for item in tools[-6:]:
        content_value = item.content
        if item.tool == "rag_retrieve" and item.data.get("evidence"):
            content_value = f"{item.content}\n{item.data.get('evidence')}"
        content = re.sub(r"\s+", " ", str(content_value or "").strip())
        lines.append(f"{item.tool}: {item.summary}. {content[:360]}")
    return "\n".join(lines)[-max_chars:]


def _parse_tool_plan(text_value: str) -> list[Any]:
    raw = str(text_value or "").strip()
    if not raw:
        return []
    for candidate in _json_candidates(raw):
        try:
            data = json.loads(candidate)
        except Exception:
            continue
        if isinstance(data, dict):
            calls = data.get("tool_calls") or data.get("tools") or data.get("plan") or []
            return calls if isinstance(calls, list) else []
        if isinstance(data, list):
            return data
    return []


def _json_candidates(raw: str) -> list[str]:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.I)
    candidates = [cleaned]
    obj_match = re.search(r"\{[\s\S]*\}", cleaned)
    if obj_match:
        candidates.append(obj_match.group(0))
    arr_match = re.search(r"\[[\s\S]*\]", cleaned)
    if arr_match:
        candidates.append(arr_match.group(0))
    return list(dict.fromkeys(candidates))


def _sanitize_tool_plan(plan: list[Any], max_steps: int) -> list[tuple[str, dict[str, Any]]]:
    cleaned: list[tuple[str, dict[str, Any]]] = []
    seen = set()
    for item in plan or []:
        if not isinstance(item, (dict, list, tuple)):
            continue
        if isinstance(item, dict):
            name = str(item.get("tool") or item.get("name") or "").strip()
            params = item.get("params") if isinstance(item.get("params"), dict) else {}
        else:
            name = str(item[0] if item else "").strip()
            params = item[1] if len(item) > 1 and isinstance(item[1], dict) else {}
        params = _normalize_tool_params(name, params)
        if not name:
            continue
        sig = json.dumps({"name": name, "params": params}, sort_keys=True, ensure_ascii=False)
        if sig in seen:
            continue
        seen.add(sig)
        cleaned.append((name, params))
        if len(cleaned) >= max_steps:
            break
    return cleaned


def _normalize_tool_params(name: str, params: dict[str, Any]) -> dict[str, Any]:
    params = dict(params or {})
    if name in {"database_overview", "tables_list", "site_map", "api_reference", "current_time"}:
        return {}
    if name in {"table_info", "table_rows"}:
        table = _safe_table(params.get("table") or params.get("table_name") or params.get("dataset") or "")
        if table:
            params["table"] = table
    if name == "tmod_search":
        query = str(params.get("query") or params.get("keyword") or params.get("term") or "").strip()
        tables = params.get("tables") or []
        if isinstance(tables, str):
            tables = [part.strip() for part in tables.split(",") if part.strip()]
        params = {"query": query, "tables": [_safe_table(t) for t in tables if _safe_table(t)], "limit": _bounded_limit(params.get("limit"), 5, 10)}
    elif name == "table_rows":
        params["query"] = str(params.get("query") or params.get("keyword") or params.get("search_text") or "").strip()
        params["limit"] = _bounded_limit(params.get("limit") or params.get("page_size"), 5, 20)
    elif name == "pubmed_search":
        pmids = _normalize_pmids(params.get("pmids") or params.get("pmid") or [])
        params = {
            "query": str(params.get("query") or params.get("term") or "").strip(),
            "pmids": pmids,
            "limit": _bounded_limit(params.get("limit") or params.get("retmax"), 5, 10),
            "sort": str(params.get("sort") or "").strip(),
        }
    elif name == "pubmed_fetch":
        pmids = _normalize_pmids(params.get("pmids") or params.get("pmid") or params.get("id") or "")
        params = {"pmids": pmids, "limit": _bounded_limit(params.get("limit"), len(pmids) or 5, 10)}
    elif name == "docs_search":
        params = {"query": str(params.get("query") or params.get("keyword") or "").strip(), "limit": _bounded_limit(params.get("limit"), 6, 10)}
    elif name == "doc_get":
        params = {"path": str(params.get("path") or params.get("filename") or "").strip()}
    elif name == "repo_search":
        params = {"query": str(params.get("query") or params.get("keyword") or "").strip(), "limit": _bounded_limit(params.get("limit"), 8, 12)}
    elif name == "repo_file":
        params = {"path": str(params.get("path") or params.get("filename") or "").strip()}
    elif name in {"sequence_search", "search_alignment"}:
        params = {"sequence": str(params.get("sequence") or params.get("query") or "").strip(), "limit": _bounded_limit(params.get("limit"), 8, 12)}
    return params


def _bounded_limit(value: Any, default: int, maximum: int) -> int:
    try:
        return max(1, min(int(value or default), maximum))
    except Exception:
        return default


def _normalize_pmids(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        raw = " ".join(str(item) for item in value)
    else:
        raw = str(value)
    seen = set()
    out = []
    for pmid in re.findall(r"\b\d{6,9}\b", raw):
        if pmid in seen:
            continue
        seen.add(pmid)
        out.append(pmid)
    return out


def _augment_plan_with_heuristics(
    plan: list[Any],
    question: str,
    deep_review: bool,
    max_steps: int,
) -> list[tuple[str, dict[str, Any]]]:
    merged = _sanitize_tool_plan(plan, max_steps)
    heuristic = _heuristic_plan(question, deep_review=deep_review)
    if not merged:
        merged = heuristic
    else:
        names = {name for name, _ in merged}
        q = str(question or "")
        if _looks_like_time_question(q) and "current_time" not in names:
            merged.insert(0, ("current_time", {}))
        if _looks_like_repo_question(q) and "repo_search" not in names:
            merged.insert(0, ("repo_search", {"query": _clean_search_query(q) or q, "limit": 8 if deep_review else 5}))
        if _looks_like_docs_question(q) and "docs_search" not in names and not any(name in {"site_map", "api_reference"} for name in names):
            merged.append(("docs_search", {"query": _clean_search_query(q) or q, "limit": 6 if deep_review else 4}))
        if _looks_like_pubmed_question(q) and "pubmed_search" not in names and "pubmed_fetch" not in names:
            pmids = _normalize_pmids(q)
            merged.append(("pubmed_fetch", {"pmids": pmids[:5]}) if pmids else ("pubmed_search", {"query": _build_pubmed_query(q), "limit": 8 if deep_review else 4, "sort": "date"}))
        if _extract_sequence_query(q) and not any(name in {"sequence_search", "search_alignment"} for name in names):
            merged.append(("sequence_search", {"sequence": _extract_sequence_query(q), "limit": 8 if deep_review else 5}))
        if _looks_like_tmodbase_data_question(q) and not any(name in {"tmod_search", "table_rows", "database_overview"} for name in names):
            clean_query = _clean_search_query(q)
            merged.append(("tmod_search", {"query": clean_query, "tables": _tables_for_question(q), "limit": 5 if deep_review else 3}))
    return _sanitize_tool_plan(merged, max_steps)


async def rag_retrieve(question: str) -> RAGResult:
    cfg = get_rag_config()
    if not cfg.get("enable"):
        return RAGResult("", "", [], [])
    q = str(question or "").strip()
    if not q:
        return RAGResult("", "", [], [])
    snippets: list[RAGSnippet] = []
    trace: list[dict[str, Any]] = []
    async with AsyncSessionLocal() as session:
        count_snippets = await _rag_count_tmod(session, q, cfg)
        snippets.extend(count_snippets)
        trace.append({"tool": "rag_count", "summary": f"{len(count_snippets)} count snippets"})

        species_snippets = await _rag_species_tmod(session, q, cfg)
        snippets.extend(species_snippets)
        trace.append({"tool": "rag_species", "summary": f"{len(species_snippets)} species snippets"})

        dataset_snippets = await _rag_dataset_tmod(session, q, cfg)
        snippets.extend(dataset_snippets)
        trace.append({"tool": "rag_dataset", "summary": f"{len(dataset_snippets)} dataset snippets"})

        modification_snippets = await _rag_modification_tmod(session, q, cfg)
        snippets.extend(modification_snippets)
        trace.append({"tool": "rag_modification", "summary": f"{len(modification_snippets)} modification snippets"})

        publication_snippets = await _rag_publication_tmod(session, q, cfg)
        snippets.extend(publication_snippets)
        trace.append({"tool": "rag_publication", "summary": f"{len(publication_snippets)} publication snippets"})

        generic_snippets = await _rag_generic_table_search(session, q, cfg, excluded={item.name for item in snippets if item.kind == "table"})
        snippets.extend(generic_snippets)
        trace.append({"tool": "rag_table_search", "summary": f"{len(generic_snippets)} generic table snippets"})

    if not (_looks_like_species_question(q) and any(item.kind == "species" for item in snippets)):
        semantic_snippets = _semantic_retrieve_tmod(q, cfg)
        snippets.extend(semantic_snippets)
        trace.append({"tool": "rag_semantic", "summary": f"{len(semantic_snippets)} semantic snippets"})
    else:
        trace.append({"tool": "rag_semantic", "summary": "0 semantic snippets; structured species evidence was already available"})

    snippets = _dedupe_rag_snippets(snippets)
    max_results = int(cfg.get("max_results") or 8)
    selected = snippets[:max_results]
    context = "\n\n".join(item.context for item in selected if item.context).strip()
    evidence = "\n".join(item.evidence for item in selected if item.evidence).strip()
    sources = []
    for item in selected:
        source = {
            "kind": item.kind,
            "name": item.name,
            "summary": item.summary,
        }
        if item.data.get("score") is not None:
            source["score"] = item.data.get("score")
        if item.kind == "species":
            source["species"] = item.data.get("species") or []
            source["by_table"] = item.data.get("by_table") or {}
        sources.append(source)
    return RAGResult(context, evidence, sources, trace)


async def _rag_count_tmod(session, question: str, cfg: dict[str, Any]) -> list[RAGSnippet]:
    q = str(question or "").lower()
    text_value = str(question or "")
    count_like = bool(re.search(r"多少|几个|数量|统计|count|how many|number of", text_value, re.I))
    if not count_like:
        return []
    tables = _tables_for_question(question)
    if re.search(r"表|数据库|overview|schema|结构", text_value, re.I):
        tables = ["dataset_entry", "entity", "modification_entry", "enzyme", "publication", "modomics", "trna_expression", "trna_de"]
    snippets = []
    for table in tables[:8]:
        try:
            count = await _count_table(session, table)
        except Exception:
            continue
        summary = f"{table} has {count} rows"
        snippets.append(RAGSnippet(
            kind="table_count",
            name=table,
            summary=summary,
            context=f"Count evidence: table `{table}` ({TABLE_DISPLAY.get(table, table)}) has {count} rows.",
            evidence=f"Table `{table}` count: {count} rows.",
            data={"table": table, "count": count},
        ))
    return snippets


async def _rag_species_tmod(session, question: str, cfg: dict[str, Any]) -> list[RAGSnippet]:
    q = str(question or "")
    if not re.search(r"物种|species|organism", q, re.I):
        return []

    max_items = max(5, int(os.getenv("TMODBASE_RAG_SPECIES_MAX", "40")))
    tables = [
        "dataset_entry",
        "modomics",
        "position",
        "ts_modification",
        "hg38",
        "mm39",
        "sce",
    ]
    species_by_table: dict[str, list[str]] = {}
    all_species: set[str] = set()
    for table in [item for item in tables if item in TABLE_ALLOWLIST]:
        try:
            columns = await _columns_for_table(session, table)
        except Exception:
            continue
        column = _first_matching_column(columns, ["species", "organism", "tRNA species"])
        if not column:
            continue
        try:
            result = await session.execute(
                text(
                    f"SELECT DISTINCT `{column}` AS species_value FROM `{table}` "
                    f"WHERE `{column}` IS NOT NULL AND CAST(`{column}` AS CHAR) <> '' LIMIT 500"
                )
            )
        except Exception:
            continue
        parsed = _parse_species_values([row[0] for row in result.fetchall()])
        if not parsed:
            continue
        species_by_table[table] = parsed
        all_species.update(parsed)

    if not all_species:
        return []

    species_list = sorted(all_species, key=lambda value: value.lower())
    shown = species_list[:max_items]
    table_lines = []
    evidence_lines = []
    for table, values in species_by_table.items():
        sample = ", ".join(values[: min(len(values), 12)])
        table_lines.append(f"- `{table}` ({TABLE_DISPLAY.get(table, table)}): {sample}")
        evidence_lines.append(f"Table `{table}` species sample: {sample}")
    if len(species_list) > len(shown):
        table_lines.append(f"- Additional distinct species not shown: {len(species_list) - len(shown)}")

    context = (
        f"Species evidence from tModBase: {len(species_list)} distinct species/organism values were found.\n"
        f"Representative species: {', '.join(shown)}\n"
        + "\n".join(table_lines)
    )
    evidence = "\n".join(evidence_lines)
    return [
        RAGSnippet(
            kind="species",
            name="species_distribution",
            summary=f"Found {len(species_list)} distinct species/organism values across {len(species_by_table)} tables",
            context=context,
            evidence=evidence,
            data={"species": species_list, "by_table": species_by_table},
        )
    ]


async def _rag_dataset_tmod(session, question: str, cfg: dict[str, Any]) -> list[RAGSnippet]:
    q = str(question or "")
    if not ("数据集" in q or re.search(r"\bdatasets?\b|GSE|GSM|SRR|sample|cell line|HEK|K562|HeLa", q, re.I)):
        return []
    query = _expand_tmod_query(_clean_search_query(q), cfg)
    return await _rag_rows_for_tables(
        session,
        query or q,
        ["dataset_entry", "entity", "trna_expression", "trna_de"],
        cfg,
        kind="table",
        label="dataset search",
    )


async def _rag_modification_tmod(session, question: str, cfg: dict[str, Any]) -> list[RAGSnippet]:
    q = str(question or "")
    q_lower = q.lower()
    if not (
        "修饰" in q
        or "酶" in q
        or re.search(r"\bmodification|modified|modomics|enzyme|writer|methyltransferase|m[0-9]?[A-Za-z]\b", q_lower, re.I)
    ):
        return []
    query = _expand_tmod_query(_clean_search_query(q), cfg)
    if re.search(r"类型|分类|有哪些|list|types?|catalog", q, re.I) and not re.search(r"\bm[0-9]?[A-Za-z]\b", q, re.I):
        query = ""
    tables = ["modification_entry", "modification_enzyme", "enzyme", "modomics", "position", "ts_modification"]
    return await _rag_rows_for_tables(session, query, tables, cfg, kind="table", label="modification search")


async def _rag_publication_tmod(session, question: str, cfg: dict[str, Any]) -> list[RAGSnippet]:
    q = str(question or "")
    if not _looks_like_pubmed_question(q):
        return []
    query = _expand_tmod_query(_clean_search_query(q), cfg)
    return await _rag_rows_for_tables(
        session,
        query or q,
        ["publication", "dataset_publication", "modification_enzyme", "disease"],
        cfg,
        kind="table",
        label="publication search",
    )


async def _rag_generic_table_search(session, question: str, cfg: dict[str, Any], excluded: set[str]) -> list[RAGSnippet]:
    if _looks_like_docs_question(question) or _looks_like_repo_question(question):
        return []
    query = _expand_tmod_query(_clean_search_query(question), cfg)
    if not query:
        return []
    tables = [table for table in _tables_for_question(question) if table not in excluded]
    return await _rag_rows_for_tables(session, query, tables, cfg, kind="table", label="keyword search")


async def _rag_rows_for_tables(
    session,
    query: str,
    tables: list[str],
    cfg: dict[str, Any],
    kind: str,
    label: str,
) -> list[RAGSnippet]:
    snippets: list[RAGSnippet] = []
    per_table = max(1, int(cfg.get("per_table") or 3))
    max_field_len = max(80, int(cfg.get("max_field_len") or 180))
    for table in [t for t in tables if _safe_table(t)][:8]:
        try:
            columns = await _columns_for_table(session, table)
            rows = await _fetch_rows(session, table, columns, query=query, limit=per_table)
        except Exception:
            continue
        if not rows:
            continue
        lines = []
        evidence_lines = []
        for idx, row in enumerate(rows, start=1):
            summary = _rag_row_summary(table, row, max_field_len=max_field_len)
            lines.append(f"{idx}. {summary}")
            evidence_lines.append(f"- `{table}` row {idx}: {summary}")
        snippets.append(RAGSnippet(
            kind=kind,
            name=table,
            summary=f"{label}: {len(rows)} rows from {table}",
            context=f"{label.title()} evidence from `{table}` ({TABLE_DISPLAY.get(table, table)}):\n" + "\n".join(lines),
            evidence="\n".join(evidence_lines),
            data={"table": table, "query": query, "rows": rows},
        ))
    return snippets


def _dedupe_rag_snippets(snippets: list[RAGSnippet]) -> list[RAGSnippet]:
    selected = []
    seen = set()
    for item in snippets:
        key = (item.kind, item.name, re.sub(r"\s+", " ", item.evidence[:240]))
        if key in seen:
            continue
        seen.add(key)
        selected.append(item)
    return selected


TMOD_QUERY_SYNONYMS = {
    "m1a": ["N1-methyladenosine", "1-methyladenosine", "adenosine N1 methylation"],
    "m5c": ["5-methylcytidine", "RNA m5C"],
    "m6a": ["N6-methyladenosine", "RNA m6A"],
    "ac4c": ["N4-acetylcytidine"],
    "trna modification": ["modified base", "modomics", "tRNA modifications"],
    "修饰": ["modification", "modified base", "modomics"],
    "hek293": ["HEK293T", "HEK-293", "human embryonic kidney"],
    "enzyme": ["writer", "methyltransferase", "modification enzyme"],
    "酶": ["enzyme", "writer", "methyltransferase"],
    "dataset": ["sample", "technology", "SRR", "experiment"],
    "数据集": ["sample", "technology", "SRR", "experiment"],
}


def _expand_tmod_query(query: str, cfg: dict[str, Any]) -> str:
    query = str(query or "").strip()
    if not query or not cfg.get("query_expand", True):
        return query
    lowered = query.lower()
    additions = []
    for key, values in TMOD_QUERY_SYNONYMS.items():
        if key.lower() in lowered:
            additions.extend(values)
    seen = set()
    merged = []
    for value in [query] + additions:
        if value and value.lower() not in seen:
            seen.add(value.lower())
            merged.append(value)
    return " ".join(merged)


def _rag_row_summary(table: str, row: dict[str, Any], max_field_len: int) -> str:
    priority = _preferred_columns(table, list(row.keys()))
    fields = []
    for key in priority:
        lower = key.lower()
        if lower in {"mismatch", "per_mismatch", "total", "align", "alignment"}:
            continue
        value = _shorten(row.get(key), max_field_len)
        if value:
            fields.append(f"{key}: {value}")
        if len(fields) >= 8:
            break
    return "; ".join(fields) or _shorten(row, max_field_len)


def _first_matching_column(columns: list[dict[str, str]], candidates: list[str]) -> str:
    names = [str(col.get("name") or "") for col in columns or []]
    lowered = {name.lower(): name for name in names}
    for candidate in candidates:
        match = lowered.get(str(candidate).lower())
        if match:
            return match
    for name in names:
        low = name.lower()
        if any(str(candidate).lower() in low for candidate in candidates):
            return name
    return ""


def _parse_species_values(values: list[Any]) -> list[str]:
    species: set[str] = set()
    for value in values:
        raw = str(value or "").strip()
        if not raw:
            continue
        for part in re.split(r"[;,/|]|\band\b", raw, flags=re.I):
            name = re.sub(r"\s+", " ", part).strip()
            if name and name.lower() not in {"nan", "none", "unknown", "na", "n/a"}:
                species.add(name)
    return sorted(species, key=lambda item: item.lower())


async def _database_overview_tool() -> ToolResult:
    tables = [
        "dataset_entry",
        "entity",
        "modification_entry",
        "enzyme",
        "publication",
        "modomics",
        "trna_expression",
        "trna_de",
        "ts",
        "position",
        "disease",
        "snp",
    ]
    counts = {}
    async with AsyncSessionLocal() as session:
        for table in tables:
            counts[table] = await _count_table(session, table)
    lines = [f"{table}: {count} rows ({TABLE_DISPLAY.get(table, table)})" for table, count in counts.items()]
    return ToolResult(
        "database_overview",
        f"Loaded row counts for {len(counts)} core tables.",
        "Core tModBase table counts:\n" + "\n".join(lines),
        {"counts": counts},
    )


async def _tables_list_tool() -> ToolResult:
    async with AsyncSessionLocal() as session:
        result = await session.execute(text("SHOW TABLES"))
        tables = [str(row[0]) for row in result.fetchall() if str(row[0]) in TABLE_ALLOWLIST]
    return ToolResult("tables_list", f"Found {len(tables)} allowed tables.", ", ".join(tables), {"tables": tables})


async def _table_info_tool(table_name: str) -> ToolResult:
    table = _safe_table(table_name)
    if not table:
        return ToolResult("table_info", "No valid table selected.", "", {"error": "invalid table"})
    async with AsyncSessionLocal() as session:
        columns = await _columns_for_table(session, table)
        count = await _count_table(session, table)
    col_text = ", ".join(f"{c['name']} ({c['type']})" for c in columns[:28])
    return ToolResult(
        "table_info",
        f"{table} has {count} rows and {len(columns)} columns.",
        f"Table `{table}` ({TABLE_DISPLAY.get(table, table)}) has {count} rows.\nColumns: {col_text}",
        {"table": table, "columns": columns, "count": count},
    )


async def _table_rows_tool(table_name: str, query: str = "", limit: int = 5) -> ToolResult:
    table = _safe_table(table_name)
    if not table:
        return ToolResult("table_rows", "No valid table selected.", "", {"error": "invalid table"})
    limit = max(1, min(limit, 20))
    async with AsyncSessionLocal() as session:
        columns = await _columns_for_table(session, table)
        rows = await _fetch_rows(session, table, columns, query=query, limit=limit)
    content = _format_rows(table, rows)
    summary = f"{table}: returned {len(rows)} rows" + (f" matching `{query}`." if query else ".")
    return ToolResult("table_rows", summary, content, {"table": table, "rows": rows})


async def _tmod_search_tool(query: str, tables: list[str], limit: int) -> ToolResult:
    query = str(query or "").strip()
    selected = [_safe_table(t) for t in tables or []]
    selected = [t for t in selected if t]
    if not selected:
        selected = ["dataset_entry", "modification_entry", "enzyme", "entity", "publication"]
    limit = max(1, min(limit, 10))
    hits = []
    async with AsyncSessionLocal() as session:
        for table in selected[:8]:
            columns = await _columns_for_table(session, table)
            rows = await _fetch_rows(session, table, columns, query=query, limit=limit)
            if rows:
                hits.append({"table": table, "rows": rows})
    if not hits:
        return ToolResult("tmod_search", f"No rows found for `{query}`.", "", {"query": query, "hits": []})
    parts = []
    total_rows = 0
    for hit in hits:
        total_rows += len(hit["rows"])
        parts.append(_format_rows(hit["table"], hit["rows"]))
    return ToolResult(
        "tmod_search",
        f"Found {total_rows} candidate rows across {len(hits)} tables for `{query}`.",
        "\n\n".join(parts),
        {"query": query, "hits": hits},
    )


async def _pubmed_search_tool(params: dict[str, Any]) -> ToolResult:
    params = params or {}
    query = str(params.get("query") or params.get("term") or "").strip()
    pmids = _normalize_pmids(params.get("pmids") or params.get("pmid") or [])
    limit = _bounded_limit(params.get("limit") or params.get("retmax"), _int_env("TMODBASE_PUBMED_RETMAX", 8), 50)
    sort = str(params.get("sort") or "relevance").strip()
    mindate = str(params.get("mindate") or "").strip()
    maxdate = str(params.get("maxdate") or "").strip()
    if not _bool_env("TMODBASE_PUBMED_ENABLE", True):
        return ToolResult("pubmed_search", "PubMed search is disabled.", "", {"query": query, "articles": [], "disabled": True})
    if not query and not pmids:
        return ToolResult("pubmed_search", "No PubMed query or PMID list was provided.", "", {"query": query, "articles": []})
    try:
        if pmids:
            articles = await asyncio.to_thread(_pubmed_summary_sync, pmids[:limit])
        else:
            articles = await asyncio.to_thread(_pubmed_search_sync, query, limit, sort, mindate, maxdate)
    except Exception as exc:
        return ToolResult("pubmed_search", f"PubMed search failed for `{query}`: {exc}", "", {"query": query, "articles": [], "error": str(exc)})
    if not articles:
        return ToolResult("pubmed_search", f"No PubMed articles found for `{query}`.", "", {"query": query, "articles": []})
    lines = [f"PubMed results for `{query}`:"]
    for idx, article in enumerate(articles, start=1):
        lines.append(f"{idx}. PMID {article.get('pmid')}: {article.get('title')} ({article.get('journal')}, {article.get('year')})")
    return ToolResult(
        "pubmed_search",
        f"Found {len(articles)} PubMed articles for `{query}`.",
        "\n".join(lines),
        {"query": query, "articles": articles},
    )


async def _pubmed_fetch_tool(params: dict[str, Any]) -> ToolResult:
    params = params or {}
    pmids = _normalize_pmids(params.get("pmids") or params.get("pmid") or params.get("id") or "")
    if not pmids:
        return ToolResult("pubmed_fetch", "No valid PMID was provided.", "", {"pmids": [], "articles": []})
    limit = _bounded_limit(params.get("limit"), len(pmids), 10)
    pmids = pmids[:limit]
    try:
        articles = await asyncio.to_thread(_pubmed_fetch_sync, pmids)
    except Exception as exc:
        return ToolResult("pubmed_fetch", f"PubMed fetch failed for PMID {', '.join(pmids)}: {exc}", "", {"pmids": pmids, "articles": [], "error": str(exc)})
    if not articles:
        return ToolResult("pubmed_fetch", f"No PubMed records returned for PMID {', '.join(pmids)}.", "", {"pmids": pmids, "articles": []})
    abstract_max = max(200, min(_int_env("TMODBASE_PUBMED_ABSTRACT_MAX_CHARS", 1200), 5000))
    trimmed = []
    lines = [f"Fetched PubMed records for {', '.join(pmids)}:"]
    for idx, article in enumerate(articles, start=1):
        item = dict(article)
        item["abstract"] = _shorten(item.get("abstract"), abstract_max)
        trimmed.append(item)
        lines.append(
            f"{idx}. PMID {item.get('pmid')}: {item.get('title')}\n"
            f"   Journal: {item.get('journal')} ({item.get('year')}); DOI: {item.get('doi') or 'n/a'}\n"
            f"   Abstract: {_shorten(item.get('abstract'), 900)}"
        )
    return ToolResult(
        "pubmed_fetch",
        f"Fetched {len(trimmed)} PubMed abstracts.",
        "\n".join(lines),
        {"pmids": pmids, "articles": trimmed, "article": trimmed[0] if trimmed else None},
    )


def _docs_list_tool() -> ToolResult:
    docs = _iter_project_files(DOC_SEARCH_ROOTS, DOC_EXTENSIONS)
    items = [{"path": _relative_path(path), "title": _doc_title(path)} for path in docs]
    content = "Available tModBase documentation:\n" + "\n".join(f"- {item['path']}: {item['title']}" for item in items[:40])
    return ToolResult("docs_list", f"Found {len(items)} local documentation files.", content, {"docs": items})


def _docs_search_tool(query: str, limit: int) -> ToolResult:
    query = str(query or "").strip()
    limit = max(1, min(limit, 12))
    hits = _search_text_files(DOC_SEARCH_ROOTS, DOC_EXTENSIONS, query, limit=limit)
    if not hits:
        return ToolResult("docs_search", f"No local docs found for `{query}`.", "", {"query": query, "hits": []})
    lines = [f"Local documentation matches for `{query}`:"]
    for idx, hit in enumerate(hits, start=1):
        lines.append(f"{idx}. {hit['path']}:{hit['line']} - {hit['snippet']}")
    return ToolResult("docs_search", f"Found {len(hits)} local documentation matches for `{query}`.", "\n".join(lines), {"query": query, "hits": hits})


def _doc_get_tool(path_value: str) -> ToolResult:
    path = _resolve_project_file(path_value, allowed_roots=DOC_SEARCH_ROOTS, extensions=DOC_EXTENSIONS)
    if not path:
        return ToolResult("doc_get", "No valid local documentation path was provided.", "", {"path": path_value, "error": "invalid path"})
    content = _read_text(path, limit=_int_env("TMODBASE_AGENT_DOC_CHARS", 8000))
    return ToolResult("doc_get", f"Loaded documentation file `{_relative_path(path)}`.", content, {"path": _relative_path(path), "content": content})


def _repo_search_tool(query: str, limit: int) -> ToolResult:
    query = str(query or "").strip()
    limit = max(1, min(limit, 20))
    hits = _search_text_files(REPO_SEARCH_ROOTS, TEXT_EXTENSIONS, query, limit=limit)
    if not hits:
        return ToolResult("repo_search", f"No source files matched `{query}`.", "", {"query": query, "hits": []})
    lines = [f"Source matches for `{query}`:"]
    for idx, hit in enumerate(hits, start=1):
        lines.append(f"{idx}. {hit['path']}:{hit['line']} - {hit['snippet']}")
    return ToolResult("repo_search", f"Found {len(hits)} source matches for `{query}`.", "\n".join(lines), {"query": query, "hits": hits})


def _repo_file_tool(path_value: str) -> ToolResult:
    path = _resolve_project_file(path_value, allowed_roots=REPO_SEARCH_ROOTS, extensions=TEXT_EXTENSIONS)
    if not path:
        return ToolResult("repo_file", "No valid source file path was provided.", "", {"path": path_value, "error": "invalid path"})
    content = _read_text(path, limit=_int_env("TMODBASE_AGENT_REPO_FILE_CHARS", 12000))
    return ToolResult("repo_file", f"Loaded source file `{_relative_path(path)}`.", content, {"path": _relative_path(path), "content": content})


async def _sequence_search_tool(sequence: str, limit: int) -> ToolResult:
    sequence = _normalize_sequence(sequence)
    if len(sequence) < 8:
        return ToolResult("sequence_search", "No sequence-like query of at least 8 bases was provided.", "", {"sequence": sequence, "hits": []})
    limit = max(1, min(limit, 20))
    if _bool_env("TMODBASE_BLAST_ENABLE", True):
        try:
            hits = await asyncio.to_thread(_sequence_blast_hits, sequence, limit)
        except Exception as exc:
            if not _bool_env("TMODBASE_BLAST_ALLOW_LIGHTWEIGHT_FALLBACK", False):
                return ToolResult(
                    "sequence_search",
                    f"BLAST sequence search failed: {exc}",
                    "",
                    {"sequence": sequence, "hits": [], "backend": "blastn", "error": str(exc)},
                )
            hits = []
        if hits:
            lines = [f"BLASTN matches for `{_shorten(sequence, 60)}`:"]
            for idx, hit in enumerate(hits, start=1):
                lines.append(
                    f"{idx}. {hit.get('label')} identity={float(hit.get('identity') or 0):.2f}%; "
                    f"alignment_length={hit.get('alignment_length')}; evalue={hit.get('evalue')}; bitscore={hit.get('bitscore')}; {hit.get('summary')}"
                )
            return ToolResult(
                "sequence_search",
                f"Found {len(hits)} BLAST sequence matches.",
                "\n".join(lines),
                {"sequence": sequence, "hits": hits, "backend": "blastn", "params": {"sequence": sequence, "limit": limit}},
            )
        if not _bool_env("TMODBASE_BLAST_ALLOW_LIGHTWEIGHT_FALLBACK", False):
            return ToolResult(
                "sequence_search",
                f"No BLAST matches found for `{_shorten(sequence, 40)}`.",
                "",
                {"sequence": sequence, "hits": [], "backend": "blastn", "params": {"sequence": sequence, "limit": limit}},
            )
    db_hits = await _sequence_db_hits(sequence, limit=limit)
    fasta_hits = _sequence_fasta_hits(sequence, limit=limit)
    hits = sorted(db_hits + fasta_hits, key=lambda item: float(item.get("score") or 0), reverse=True)[:limit]
    if not hits:
        return ToolResult("sequence_search", f"No sequence matches found for `{_shorten(sequence, 40)}`.", "", {"sequence": sequence, "hits": []})
    lines = [f"Sequence search matches for `{_shorten(sequence, 60)}`:"]
    for idx, hit in enumerate(hits, start=1):
        label = hit.get("label") or hit.get("table") or hit.get("source")
        lines.append(f"{idx}. {label} score={hit.get('score'):.3f}; {hit.get('summary')}")
    return ToolResult("sequence_search", f"Found {len(hits)} sequence/reference matches.", "\n".join(lines), {"sequence": sequence, "hits": hits})


def _site_map_tool() -> ToolResult:
    items = [
        {"path": "/#/ai-agent", "description": "tModBase AI assistant"},
        {"path": "/chat/api/models", "description": "AI model configuration"},
        {"path": "/chat/api/open", "description": "Open a chat session"},
        {"path": "/chat/api/chat_message/{chat_id}", "description": "SSE chat endpoint"},
        {"path": "/graphql", "description": "Existing tModBase GraphQL API"},
    ]
    content = "tModBase site/API map:\n" + "\n".join(f"- {item['path']}: {item['description']}" for item in items)
    return ToolResult("site_map", f"Returned {len(items)} tModBase site/API entries.", content, {"items": items})


def _api_reference_tool() -> ToolResult:
    items = [
        {"method": "GET", "path": "/chat/api/models", "description": "List installed/available assistant models."},
        {"method": "GET", "path": "/chat/api/open", "description": "Create a chat session id."},
        {"method": "POST", "path": "/chat/api/chat_message/{chat_id}", "description": "Send a user message and stream status/tool/judge/content events."},
        {"method": "GET", "path": "/chat/api/application/profile", "description": "Assistant profile metadata for the frontend."},
    ]
    content = "tModBase AI API reference:\n" + "\n".join(f"- {item['method']} {item['path']}: {item['description']}" for item in items)
    return ToolResult("api_reference", f"Returned {len(items)} AI API endpoints.", content, {"items": items})


def _current_time_tool(params: dict[str, Any]) -> ToolResult:
    tz_name = str(params.get("timezone") or os.getenv("TMODBASE_AGENT_TIMEZONE", "Asia/Shanghai")).strip()
    try:
        now = datetime.now(ZoneInfo(tz_name))
    except Exception:
        tz_name = "UTC"
        now = datetime.now(ZoneInfo("UTC"))
    content = f"Current time in {tz_name}: {now.isoformat(timespec='seconds')}"
    return ToolResult("current_time", content, content, {"timezone": tz_name, "iso": now.isoformat()})


def _pubmed_search_sync(query: str, limit: int, sort: str = "relevance", mindate: str = "", maxdate: str = "") -> list[dict[str, Any]]:
    base = os.getenv("TMODBASE_PUBMED_EUTILS_BASE", "https://eutils.ncbi.nlm.nih.gov/entrez/eutils").rstrip("/")
    params = {"db": "pubmed", "term": query, "retmode": "json", "retmax": limit}
    if sort:
        params["sort"] = sort
    if mindate or maxdate:
        params["mindate"] = mindate
        params["maxdate"] = maxdate
        params["datetype"] = "pdat"
    _add_pubmed_identity(params)
    data = _get_json(f"{base}/esearch.fcgi?{urlencode(params)}", timeout=_float_env("TMODBASE_PUBMED_TIMEOUT", 12.0))
    ids = [str(item) for item in (data.get("esearchresult", {}).get("idlist") or []) if str(item).strip()]
    return _pubmed_summary_sync(ids[:limit]) if ids else []


def _pubmed_summary_sync(pmids: list[str]) -> list[dict[str, Any]]:
    ids = _normalize_pmids(pmids)
    if not ids:
        return []
    base = os.getenv("TMODBASE_PUBMED_EUTILS_BASE", "https://eutils.ncbi.nlm.nih.gov/entrez/eutils").rstrip("/")
    params = {"db": "pubmed", "id": ",".join(ids), "retmode": "json"}
    _add_pubmed_identity(params)
    data = _get_json(f"{base}/esummary.fcgi?{urlencode(params)}", timeout=_float_env("TMODBASE_PUBMED_TIMEOUT", 12.0))
    result = data.get("result") or {}
    records = []
    for pmid in result.get("uids") or ids:
        item = result.get(str(pmid)) or {}
        if not item:
            continue
        authors = []
        for author in item.get("authors") or []:
            if isinstance(author, dict) and author.get("name"):
                authors.append(str(author.get("name")))
        doi = ""
        for aid in item.get("articleids") or []:
            if isinstance(aid, dict) and str(aid.get("idtype") or "").lower() == "doi":
                doi = str(aid.get("value") or "")
                break
        pubdate = str(item.get("pubdate") or "")
        year_match = re.search(r"\b(19|20)\d{2}\b", pubdate)
        records.append({
            "pmid": str(pmid),
            "title": re.sub(r"\s+", " ", str(item.get("title") or "")).strip(),
            "journal": str(item.get("fulljournalname") or item.get("source") or ""),
            "year": year_match.group(0) if year_match else pubdate,
            "pubdate": pubdate,
            "authors": ", ".join(authors[:8]),
            "doi": doi,
            "abstract": "",
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
        })
    by_id = {record.get("pmid"): record for record in records}
    return [by_id[item] for item in ids if item in by_id] or records


def _pubmed_fetch_sync(pmids: list[str]) -> list[dict[str, Any]]:
    ids = [str(item).strip() for item in pmids if str(item).strip()]
    if not ids:
        return []
    base = os.getenv("TMODBASE_PUBMED_EUTILS_BASE", "https://eutils.ncbi.nlm.nih.gov/entrez/eutils").rstrip("/")
    params = {"db": "pubmed", "id": ",".join(ids), "retmode": "xml"}
    _add_pubmed_identity(params)
    xml_text = _get_text(f"{base}/efetch.fcgi?{urlencode(params)}", timeout=_float_env("TMODBASE_PUBMED_TIMEOUT", 12.0))
    root = ET.fromstring(xml_text)
    articles = []
    for article_node in root.findall(".//PubmedArticle"):
        pmid = _xml_text(article_node, ".//MedlineCitation/PMID")
        title = _xml_text(article_node, ".//Article/ArticleTitle")
        journal = _xml_text(article_node, ".//Journal/Title") or _xml_text(article_node, ".//Journal/ISOAbbreviation")
        year = _xml_text(article_node, ".//PubDate/Year") or _xml_text(article_node, ".//PubDate/MedlineDate")
        abstract_parts = [node_text for node_text in (_node_text(node) for node in article_node.findall(".//Abstract/AbstractText")) if node_text]
        author_names = []
        for author in article_node.findall(".//AuthorList/Author")[:8]:
            name = " ".join(part for part in [_xml_text(author, "ForeName"), _xml_text(author, "LastName")] if part)
            if name:
                author_names.append(name)
        doi = ""
        for node in article_node.findall(".//ArticleIdList/ArticleId"):
            if str(node.attrib.get("IdType") or "").lower() == "doi":
                doi = _node_text(node)
                break
        articles.append({
            "pmid": pmid,
            "title": re.sub(r"\s+", " ", title).strip(),
            "journal": journal,
            "year": year,
            "authors": ", ".join(author_names),
            "doi": doi,
            "abstract": "\n".join(abstract_parts),
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else "",
        })
    by_id = {article.get("pmid"): article for article in articles}
    return [by_id[item] for item in ids if item in by_id] or articles


def _add_pubmed_identity(params: dict[str, Any]) -> None:
    api_key = os.getenv("TMODBASE_PUBMED_API_KEY", "").strip()
    email = os.getenv("TMODBASE_PUBMED_EMAIL", "").strip()
    if api_key:
        params["api_key"] = api_key
    if email:
        params["email"] = email
    params["tool"] = os.getenv("TMODBASE_PUBMED_TOOL", "tModBaseAI")


def _get_json(url: str, timeout: float) -> dict[str, Any]:
    return json.loads(_get_text(url, timeout))


def _get_text(url: str, timeout: float) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "tModBaseAI/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _xml_text(node: ET.Element, path: str) -> str:
    found = node.find(path)
    return _node_text(found) if found is not None else ""


def _node_text(node: ET.Element | None) -> str:
    if node is None:
        return ""
    return re.sub(r"\s+", " ", "".join(node.itertext())).strip()


def _iter_project_files(roots: list[Path], extensions: set[str], max_file_size: int = 512_000) -> list[Path]:
    files = []
    seen = set()
    for root in roots:
        root = root.resolve()
        if not _is_inside_project(root) or not root.exists():
            continue
        candidates = [root] if root.is_file() else root.rglob("*")
        for path in candidates:
            if not path.is_file() or path.suffix.lower() not in extensions:
                continue
            try:
                resolved = path.resolve()
                if (
                    resolved in seen
                    or not _is_inside_project(resolved)
                    or any(part in EXCLUDED_SEARCH_DIRS for part in resolved.relative_to(PROJECT_ROOT).parts)
                    or resolved.stat().st_size > max_file_size
                ):
                    continue
            except OSError:
                continue
            seen.add(resolved)
            files.append(resolved)
    return sorted(files, key=lambda item: _relative_path(item))


def _search_text_files(roots: list[Path], extensions: set[str], query: str, limit: int) -> list[dict[str, Any]]:
    terms = _search_terms(query)
    if not terms:
        return []
    hits = []
    for path in _iter_project_files(roots, extensions):
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        scored_lines = []
        lower_lines = [line.lower() for line in lines]
        for idx, lower_line in enumerate(lower_lines, start=1):
            score = sum(1 for term in terms if term.lower() in lower_line)
            if score:
                scored_lines.append((score, idx, lines[idx - 1]))
        if not scored_lines:
            text_value = "\n".join(lower_lines)
            score = sum(1 for term in terms if term.lower() in text_value)
            if score:
                scored_lines.append((score, 1, lines[0] if lines else ""))
        for score, line_no, line in sorted(scored_lines, key=lambda item: item[0], reverse=True)[:3]:
            hits.append({
                "path": _relative_path(path),
                "line": line_no,
                "score": score,
                "snippet": _shorten(line.strip() or _doc_title(path), 220),
            })
            if len(hits) >= limit:
                return hits
    return hits


def _doc_title(path: Path) -> str:
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines()[:20]:
            line = line.strip()
            if line.startswith("#"):
                return line.lstrip("#").strip()
            if line:
                return _shorten(line, 80)
    except OSError:
        pass
    return path.name


def _resolve_project_file(path_value: str, allowed_roots: list[Path], extensions: set[str]) -> Path | None:
    raw = str(path_value or "").strip().lstrip("./")
    if not raw:
        return None
    candidates = [PROJECT_ROOT / raw]
    for root in allowed_roots:
        candidates.append(root / raw)
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if not resolved.is_file() or resolved.suffix.lower() not in extensions:
            continue
        if _is_inside_project(resolved) and any(_is_inside_root(resolved, root.resolve()) for root in allowed_roots if root.exists()):
            return resolved
    return None


def _read_text(path: Path, limit: int) -> str:
    text_value = path.read_text(encoding="utf-8", errors="replace")
    if len(text_value) > limit:
        return text_value[:limit].rstrip() + "\n..."
    return text_value


def get_rag_embedding_status() -> dict[str, Any]:
    cfg = get_rag_config()
    path = Path(cfg["embedding_index"])
    count = 0
    if path.exists():
        try:
            with path.open("r", encoding="utf-8") as handle:
                count = sum(1 for line in handle if line.strip())
        except OSError:
            count = 0
    return {
        "enabled": bool(cfg.get("semantic_enable")),
        "auto_build": bool(cfg.get("semantic_auto_build")),
        "model": cfg.get("embedding_model"),
        "index_path": str(path.relative_to(PROJECT_ROOT)) if _is_inside_project(path) else str(path),
        "exists": path.exists(),
        "records": count,
        "updated_at": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds") if path.exists() else "",
    }


async def rebuild_rag_embedding_index() -> dict[str, Any]:
    cfg = get_rag_config()
    records: list[dict[str, Any]] = []
    per_table = max(1, int(cfg.get("embedding_rows_per_table") or 40))
    async with AsyncSessionLocal() as session:
        for table in sorted(TABLE_ALLOWLIST):
            try:
                columns = await _columns_for_table(session, table)
                rows = await _fetch_rows(session, table, columns, query="", limit=per_table)
            except Exception:
                continue
            for idx, row in enumerate(rows, start=1):
                summary = _rag_row_summary(table, row, max_field_len=300)
                if not summary:
                    continue
                records.append({
                    "id": f"table:{table}:{_stable_row_id(row, idx)}",
                    "kind": "row",
                    "table": table,
                    "title": f"{table} row {_stable_row_id(row, idx)}",
                    "text": f"table: {table}\n{summary}",
                    "fields": [[key, _shorten(value, 300)] for key, value in row.items() if _shorten(value, 300)][:10],
                })
    records.extend(_embedding_doc_records(cfg))
    embedded = await asyncio.to_thread(_embed_records_sync, records, cfg)
    path = Path(cfg["embedding_index"])
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for item in embedded:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")
    return {**get_rag_embedding_status(), "written": len(embedded)}


def _semantic_retrieve_tmod(question: str, cfg: dict[str, Any] | None = None) -> list[RAGSnippet]:
    cfg = cfg or get_rag_config()
    if not cfg.get("semantic_enable"):
        return []
    path = Path(cfg["embedding_index"])
    if not path.exists() and cfg.get("semantic_auto_build"):
        return []
    index = _load_embedding_records(path)
    if not index:
        return []
    try:
        qvec = _ollama_embedding(str(cfg.get("embedding_model") or ""), question, timeout=float(cfg.get("embedding_timeout") or 60.0))
    except Exception:
        return []
    allow_doc_hits = _looks_like_docs_question(question) or _looks_like_repo_question(question)
    scored = []
    for item in index:
        if item.get("kind") == "doc" and not allow_doc_hits:
            continue
        if item.get("kind") != "doc" and allow_doc_hits:
            continue
        score = _cosine_similarity(qvec, item.get("embedding") or [])
        if score > 0:
            scored.append((score, item))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    snippets = []
    for idx, (score, item) in enumerate(scored[: max(1, int(cfg.get("max_results") or 8))], start=1):
        kind = "semantic_doc" if item.get("kind") == "doc" else "semantic_row"
        name = str(item.get("source") or item.get("table") or item.get("id") or f"semantic:{idx}")
        text_value = _shorten(item.get("text"), 700)
        snippets.append(RAGSnippet(
            kind=kind,
            name=name,
            summary=f"semantic match score={score:.3f}",
            context=f"Semantic RAG match {idx} ({name}, score={score:.3f}): {text_value}",
            evidence=f"Semantic match `{name}` score={score:.3f}: {text_value}",
            data={"score": round(score, 4), "item": item},
        ))
    return snippets


def _embedding_doc_records(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    records = []
    chunk_size = max(200, int(cfg.get("embedding_chunk_size") or 900))
    overlap = max(0, min(int(cfg.get("embedding_chunk_overlap") or 120), chunk_size // 2))
    max_chunks = max(0, int(cfg.get("embedding_docs_max_chunks") or 80))
    for path in _iter_project_files(DOC_SEARCH_ROOTS, DOC_EXTENSIONS, max_file_size=1_000_000):
        try:
            raw = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        text_value = _markdown_to_plain_text(raw)
        if not text_value:
            continue
        start = 0
        chunk_no = 0
        while start < len(text_value):
            chunk = text_value[start: start + chunk_size].strip()
            if chunk:
                rel = _relative_path(path)
                records.append({
                    "id": f"doc:{rel}:chunk-{chunk_no:04d}",
                    "kind": "doc",
                    "source": rel,
                    "title": _doc_title(path),
                    "text": chunk,
                })
                if max_chunks and len(records) >= max_chunks:
                    return records
            chunk_no += 1
            start += max(1, chunk_size - overlap)
    return records


def _embed_records_sync(records: list[dict[str, Any]], cfg: dict[str, Any]) -> list[dict[str, Any]]:
    model = str(cfg.get("embedding_model") or "").strip()
    timeout = float(cfg.get("embedding_timeout") or 60.0)
    embedded = []
    for record in records:
        text_value = str(record.get("text") or "").strip()
        if not text_value:
            continue
        try:
            vector = _ollama_embedding(model, text_value, timeout=timeout)
        except Exception:
            continue
        embedded.append({**record, "embedding": vector, "updated_at": datetime.now().isoformat(timespec="seconds")})
    return embedded


def _ollama_embedding(model: str, text_value: str, timeout: float) -> list[float]:
    base = os.getenv("TMODBASE_OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    model = model or os.getenv("TMODBASE_RAG_EMBED_MODEL", "nomic-embed-text:latest")
    payload = {"model": model, "prompt": str(text_value or "")}
    data = _post_json(f"{base}/api/embeddings", payload, headers={"Content-Type": "application/json"}, timeout=timeout)
    embedding = data.get("embedding") or []
    if embedding:
        return [float(value) for value in embedding]
    payload = {"model": model, "input": str(text_value or "")}
    data = _post_json(f"{base}/api/embed", payload, headers={"Content-Type": "application/json"}, timeout=timeout)
    embeddings = data.get("embeddings") or []
    if embeddings and isinstance(embeddings[0], list):
        return [float(value) for value in embeddings[0]]
    raise RuntimeError("Ollama embedding response did not include an embedding vector")


def _load_embedding_records(path: Path) -> list[dict[str, Any]]:
    if not path.exists() or not _is_inside_project(path):
        return []
    records = []
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    item = json.loads(line)
                except Exception:
                    continue
                if isinstance(item.get("embedding"), list):
                    records.append(item)
    except OSError:
        return []
    return records


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if not left_norm or not right_norm:
        return 0.0
    return dot / (left_norm * right_norm)


def _stable_row_id(row: dict[str, Any], fallback: int) -> str:
    for key in ["id", "mod_id", "ID", "pmid", "PMID", "name", "dataset"]:
        value = row.get(key)
        if value is not None and str(value).strip():
            return re.sub(r"[^A-Za-z0-9_.:-]+", "_", str(value).strip())[:80]
    digest = hashlib.sha1(json.dumps(row, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:12]
    return f"{fallback}-{digest}"


def _markdown_to_plain_text(raw: str) -> str:
    text_value = re.sub(r"```[\s\S]*?```", " ", str(raw or ""))
    text_value = re.sub(r"`([^`]+)`", r"\1", text_value)
    text_value = re.sub(r"!\[[^\]]*\]\([^)]+\)", " ", text_value)
    text_value = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text_value)
    text_value = re.sub(r"^[#>*\-\s]+", "", text_value, flags=re.M)
    return re.sub(r"\s+", " ", text_value).strip()


def _relative_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(PROJECT_ROOT))
    except Exception:
        return path.name


def _is_inside_project(path: Path) -> bool:
    return _is_inside_root(path, PROJECT_ROOT)


def _is_inside_root(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except Exception:
        return False


async def _sequence_db_hits(sequence: str, limit: int) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    kmer = sequence[: min(16, max(8, len(sequence) // 2))]
    async with AsyncSessionLocal() as session:
        for table in ["entity", "modomics", "hg38", "mm39", "sce", "ts"]:
            columns = await _columns_for_table(session, table)
            seq_cols = _sequence_columns(columns)
            if not seq_cols:
                continue
            names = [col["name"] for col in columns]
            selected = list(dict.fromkeys(_preferred_columns(table, names) + seq_cols))[:12]
            where = " OR ".join(f"CAST(`{col}` AS CHAR) LIKE :q" for col in seq_cols[:6])
            sql = f"SELECT {', '.join(f'`{name}`' for name in selected)} FROM `{table}` WHERE {where} LIMIT :limit"
            try:
                result = await session.execute(text(sql), {"q": f"%{kmer}%", "limit": max(20, limit * 5)})
            except Exception:
                continue
            for row in result.fetchall():
                row_dict = dict(row._mapping)
                best = 0.0
                best_col = ""
                for col in seq_cols:
                    score = _sequence_similarity(sequence, _normalize_sequence(row_dict.get(col)))
                    if score > best:
                        best = score
                        best_col = col
                if best > 0:
                    hits.append({
                        "source": "database",
                        "table": table,
                        "label": f"{table}.{best_col}",
                        "score": best,
                        "summary": _sequence_row_summary(table, row_dict, best_col),
                        "row": row_dict,
                    })
    return sorted(hits, key=lambda item: float(item.get("score") or 0), reverse=True)[:limit]


def _sequence_fasta_hits(sequence: str, limit: int) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    for path in _iter_project_files([REFERENCE_ROOT], FASTA_EXTENSIONS, max_file_size=16_000_000):
        for record in _read_fasta(path):
            score = _sequence_similarity(sequence, record["sequence"])
            if score > 0:
                hits.append({
                    "source": "reference",
                    "path": _relative_path(path),
                    "label": record["header"],
                    "score": score,
                    "summary": f"{_relative_path(path)}; length={len(record['sequence'])}",
                })
    return sorted(hits, key=lambda item: float(item.get("score") or 0), reverse=True)[:limit]


def _sequence_blast_hits(sequence: str, limit: int) -> list[dict[str, Any]]:
    blastn = shutil.which(os.getenv("TMODBASE_BLASTN_BIN", "blastn"))
    if not blastn:
        raise RuntimeError("blastn was not found in PATH; install BLAST+ in the project conda environment.")
    db_prefix = Path(os.getenv("TMODBASE_BLAST_DB_PREFIX", str(DEFAULT_BLAST_DB_PREFIX))).resolve()
    if PROJECT_ROOT not in db_prefix.parents and db_prefix != PROJECT_ROOT:
        raise RuntimeError("TMODBASE_BLAST_DB_PREFIX must stay inside the tModBase project directory.")
    if not _blast_db_ready(db_prefix):
        raise RuntimeError(f"BLAST database is not built at {db_prefix}; run scripts/build_blast_db.py first.")
    BLAST_DIR.mkdir(parents=True, exist_ok=True)
    query_path = BLAST_DIR / f"query_{uuid.uuid4().hex}.fa"
    outfmt = "6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore qseq sseq stitle"
    try:
        query_path.write_text(f">query\n{sequence}\n", encoding="utf-8")
        cmd = [
            blastn,
            "-query",
            str(query_path),
            "-db",
            str(db_prefix),
            "-task",
            os.getenv("TMODBASE_BLAST_TASK", "blastn-short" if len(sequence) < 50 else "blastn"),
            "-outfmt",
            outfmt,
            "-max_target_seqs",
            str(max(1, min(limit, 50))),
            "-evalue",
            os.getenv("TMODBASE_BLAST_EVALUE", "10"),
            "-dust",
            os.getenv("TMODBASE_BLAST_DUST", "no"),
        ]
        completed = subprocess.run(
            cmd,
            cwd=str(PROJECT_ROOT),
            check=False,
            capture_output=True,
            text=True,
            timeout=_float_env("TMODBASE_BLAST_TIMEOUT", 20.0),
        )
    finally:
        try:
            query_path.unlink()
        except OSError:
            pass
    if completed.returncode != 0:
        stderr = _shorten(completed.stderr.strip(), 400)
        raise RuntimeError(stderr or f"blastn exited with status {completed.returncode}")
    hits: list[dict[str, Any]] = []
    for line in completed.stdout.splitlines():
        parts = line.split("\t", 14)
        if len(parts) < 15:
            continue
        _, subject, pident, aln_len, mismatch, gapopen, qstart, qend, sstart, send, evalue, bitscore, qseq, sseq, title = parts
        try:
            identity = float(pident)
            score = float(bitscore)
        except ValueError:
            identity = 0.0
            score = 0.0
        hits.append({
            "source": "blast",
            "label": title or subject,
            "subject_id": subject,
            "identity": identity,
            "score": score,
            "alignment_length": _safe_int(aln_len),
            "mismatch": _safe_int(mismatch),
            "gap_open": _safe_int(gapopen),
            "qstart": _safe_int(qstart),
            "qend": _safe_int(qend),
            "sstart": _safe_int(sstart),
            "send": _safe_int(send),
            "evalue": evalue,
            "bitscore": bitscore,
            "qseq": qseq,
            "sseq": sseq,
            "summary": f"{subject}; query {qstart}-{qend}; subject {sstart}-{send}",
        })
    return sorted(hits, key=lambda item: (float(item.get("score") or 0), float(item.get("identity") or 0)), reverse=True)[:limit]


def _blast_db_ready(db_prefix: Path) -> bool:
    return any((db_prefix.with_suffix(suffix)).exists() for suffix in [".nsq", ".00.nsq", ".ndb"])


def _safe_int(value: Any) -> int:
    try:
        return int(float(str(value)))
    except Exception:
        return 0


def _read_fasta(path: Path) -> list[dict[str, str]]:
    records = []
    header = ""
    chunks: list[str] = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith(">"):
            if header and chunks:
                records.append({"header": header, "sequence": _normalize_sequence("".join(chunks))})
            header = line[1:].strip() or path.name
            chunks = []
        else:
            chunks.append(line)
    if header and chunks:
        records.append({"header": header, "sequence": _normalize_sequence("".join(chunks))})
    return records


def _sequence_columns(columns: list[dict[str, str]]) -> list[str]:
    selected = []
    for col in columns:
        name = str(col.get("name") or "")
        lower = name.lower()
        if any(token in lower for token in ["seq", "sequence", "alignment"]):
            selected.append(name)
    return selected


def _sequence_similarity(query: str, candidate: str) -> float:
    query = _normalize_sequence(query)
    candidate = _normalize_sequence(candidate)
    if not query or not candidate:
        return 0.0
    if query in candidate or candidate in query:
        return min(len(query), len(candidate)) / max(len(query), len(candidate))
    if len(query) >= 12:
        kmers = {query[idx: idx + 8] for idx in range(max(1, len(query) - 7))}
        candidate_hits = sum(1 for kmer in kmers if kmer in candidate)
        if candidate_hits:
            return min(0.95, 0.35 + candidate_hits / max(1, len(kmers)))
    return difflib.SequenceMatcher(None, query[:240], candidate[:240]).ratio() * 0.45


def _sequence_row_summary(table: str, row: dict[str, Any], sequence_column: str) -> str:
    fields = []
    for key in ["id", "name", "dataset", "species", "mod", "mod_name", "position"]:
        value = _shorten(row.get(key), 80)
        if value:
            fields.append(f"{key}: {value}")
    seq_value = _shorten(row.get(sequence_column), 90)
    if seq_value:
        fields.append(f"{sequence_column}: {seq_value}")
    return "; ".join(fields) or f"{table} row"


async def _columns_for_table(session, table: str) -> list[dict[str, str]]:
    result = await session.execute(text(f"DESCRIBE `{table}`"))
    return [{"name": str(row[0]), "type": str(row[1])} for row in result.fetchall()]


async def _count_table(session, table: str) -> int:
    result = await session.execute(text(f"SELECT COUNT(*) FROM `{table}`"))
    return int(result.scalar() or 0)


async def _fetch_rows(session, table: str, columns: list[dict[str, str]], query: str, limit: int) -> list[dict[str, Any]]:
    names = [c["name"] for c in columns]
    selected = _preferred_columns(table, names)
    select_sql = ", ".join(f"`{name}`" for name in selected)
    params: dict[str, Any] = {"limit": limit}
    where = ""
    query = str(query or "").strip()
    if query:
        search_cols = [c["name"] for c in columns if _is_text_type(c["type"])]
        if search_cols:
            where_parts = []
            terms = _search_terms(query)
            for col_idx, col in enumerate(search_cols[:18]):
                for term_idx, term in enumerate(terms):
                    key = f"q{col_idx}_{term_idx}"
                    where_parts.append(f"CAST(`{col}` AS CHAR) LIKE :{key}")
                    params[key] = f"%{term}%"
            where = "WHERE " + " OR ".join(where_parts)
    sql = f"SELECT {select_sql} FROM `{table}` {where} LIMIT :limit"
    result = await session.execute(text(sql), params)
    return [dict(row._mapping) for row in result.fetchall()]


def _preferred_columns(table: str, names: list[str]) -> list[str]:
    preferred = {
        "dataset_entry": ["id", "dataset", "species", "technology", "sample", "treatment", "technology_class"],
        "entity": ["id", "name", "dataset", "seq", "mismatch", "per_mismatch", "total"],
        "modification_entry": ["mod_id", "mod_name", "mod_full_name", "mod_category", "mod_site", "mod_related_enzyme_human"],
        "enzyme": ["id", "enz_name", "full_name", "category", "type", "uniprot"],
        "modification_enzyme": ["id", "modification_name", "enzyme_name", "position", "organism", "pmid"],
        "publication": ["Title", "Author", "Year", "Journal", "DOI", "URL", "Abstract"],
        "modomics": ["id", "mod", "mod_name", "species", "position", "sequence"],
        "trna_expression": ["id", "name", "dataset", "expression", "species"],
        "trna_de": ["id", "name", "dataset", "log2fc", "pvalue"],
        "position": ["id", "position", "modification", "species", "dataset"],
        "disease": ["id", "disease", "modification", "gene", "pmid"],
        "snp": ["id", "snp", "gene", "position", "species"],
    }.get(table, [])
    selected = [name for name in preferred if name in names]
    if len(selected) < 6:
        selected.extend([name for name in names if name not in selected][: 8 - len(selected)])
    return selected[:10] or names[:10]


def _format_rows(table: str, rows: list[dict[str, Any]]) -> str:
    if not rows:
        return f"Table `{table}` returned no rows."
    lines = [f"Table `{table}` ({TABLE_DISPLAY.get(table, table)}):"]
    for idx, row in enumerate(rows, start=1):
        parts = []
        for key, value in row.items():
            if str(key).lower() in {"mismatch", "per_mismatch", "total", "align", "alignment"}:
                continue
            value_text = _shorten(value)
            if value_text:
                parts.append(f"{key}={value_text}")
        lines.append(f"{idx}. " + "; ".join(parts[:6]))
    return "\n".join(lines)


def _local_answer(question: str, tools: list[ToolResult]) -> str:
    if not tools:
        return "I could not retrieve relevant tModBase evidence for this question."
    synthesized = _synthesize_tool_answer(question, tools)
    if synthesized:
        return synthesized
    overview = next((t for t in tools if t.tool == "database_overview"), None)
    search = next((t for t in tools if t.tool in {"tmod_search", "table_rows"} and t.content), None)
    if search:
        return (
            "I searched the tModBase database and found the following relevant records. "
            "Use the evidence panel for the exact tables and rows.\n\n"
            + search.content[:2400]
        )
    if overview:
        return "Here is the current tModBase database overview from the live MySQL tables.\n\n" + overview.content
    joined = "\n\n".join(t.content for t in tools if t.content)
    return joined or "The assistant ran database tools, but no displayable records were returned."


def _synthesize_tool_answer(question: str, tools: list[ToolResult]) -> str:
    q = str(question or "")
    lang = _detect_language(q)
    pubmed_articles = _collect_pubmed_articles(tools)
    doc_hits = _collect_hits_for_tool(tools, "docs_search")
    repo_hits = _collect_hits_for_tool(tools, "repo_search")
    sequence_hits = _collect_hits_for_tool(tools, "sequence_search")
    row_hits = _collect_tool_rows(tools)
    if pubmed_articles and _looks_like_pubmed_question(q):
        return _summarize_pubmed_articles(pubmed_articles, lang)
    if sequence_hits:
        return _summarize_sequence_hits(sequence_hits, lang)
    if row_hits:
        if _asks_dataset(q):
            return _summarize_dataset_hits(q, row_hits, lang)
        if _asks_enzyme(q):
            return _summarize_enzyme_hits(q, row_hits, lang)
        return _summarize_generic_hits(q, row_hits, lang)
    if pubmed_articles:
        return _summarize_pubmed_articles(pubmed_articles, lang)
    if doc_hits:
        return _summarize_file_hits("文档" if lang == "zh" else "documentation", doc_hits, lang)
    if repo_hits:
        return _summarize_file_hits("源码" if lang == "zh" else "source code", repo_hits, lang)
    table_infos = [tool for tool in tools if tool.tool == "table_info" and tool.data.get("table")]
    if table_infos:
        return _summarize_table_info(table_infos, lang)
    overview = next((tool for tool in tools if tool.tool == "database_overview"), None)
    if overview:
        return _summarize_database_overview(overview, lang)
    return ""


def _collect_tool_rows(tools: list[ToolResult]) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    for tool in tools:
        data = tool.data or {}
        if tool.tool == "tmod_search":
            for hit in data.get("hits") or []:
                table = str(hit.get("table") or "")
                for row in hit.get("rows") or []:
                    hits.append({"table": table, "row": row})
        elif tool.tool == "table_rows":
            table = str(data.get("table") or "")
            for row in data.get("rows") or []:
                hits.append({"table": table, "row": row})
    return hits


def _collect_pubmed_articles(tools: list[ToolResult]) -> list[dict[str, Any]]:
    articles = []
    seen = set()
    for tool in tools:
        data = tool.data or {}
        if tool.tool == "pubmed_search":
            candidates = data.get("articles") or []
        elif tool.tool == "pubmed_fetch":
            candidates = data.get("articles") or ([data.get("article")] if data.get("article") else [])
        else:
            candidates = []
        for article in candidates:
            pmid = str((article or {}).get("pmid") or "")
            if pmid and pmid not in seen:
                seen.add(pmid)
                articles.append(article)
    return articles


def _extract_candidate_pmids_by_model(question: str, tools: list[ToolResult], workflow: dict[str, Any]) -> list[str]:
    deterministic = _extract_candidate_pmids(question, tools)
    if not workflow.get("pmid_extractor_enable", True):
        return deterministic
    cfg = get_model_config()
    model = str(cfg.get("active_model") or "").strip()
    provider = _provider_for_model(model)
    if provider not in {"ollama", "deepseek"}:
        return deterministic
    context = _pubmed_candidate_context(question, tools)
    if not context:
        return deterministic
    messages = [
        {"role": "system", "content": _pmid_extractor_prompt()},
        {"role": "user", "content": context},
    ]
    try:
        data = _extract_json_object(_call_llm_once(
            provider,
            model,
            messages,
            timeout=float(workflow.get("pmid_extractor_timeout") or 10.0),
        ))
    except Exception:
        return deterministic
    proposed = _normalize_pmids(data.get("pmids") or [])
    valid = []
    for pmid in proposed:
        if re.search(rf"\b{re.escape(pmid)}\b", context) and pmid not in valid:
            valid.append(pmid)
    for pmid in deterministic:
        if pmid not in valid:
            valid.append(pmid)
    return valid


def _extract_candidate_pmids(question: str, tools: list[ToolResult]) -> list[str]:
    pmids = _normalize_pmids(question)
    for tool in tools:
        data = tool.data or {}
        pmids.extend(_normalize_pmids(tool.content))
        if tool.tool in {"pubmed_search", "pubmed_fetch"}:
            for article in _collect_pubmed_articles([tool]):
                pmids.extend(_normalize_pmids(article.get("pmid")))
        for item in _collect_rows_from_tool(tool):
            pmids.extend(_extract_pmids_from_row(item.get("table") or "", item.get("row") or {}))
    seen = set()
    out = []
    for pmid in pmids:
        if pmid in seen:
            continue
        seen.add(pmid)
        out.append(pmid)
    return out


def _extract_pmids_from_row(table: str, row: dict[str, Any]) -> list[str]:
    if not isinstance(row, dict):
        return []
    pmids = []
    for key, value in row.items():
        key_text = str(key or "").lower()
        if "pmid" in key_text or "pubmed" in key_text:
            pmids.extend(_normalize_pmids(value))
        elif str(table or "").lower() == "publication" and key_text in {"accession", "id"}:
            pmids.extend(_normalize_pmids(value))
    seen = set()
    out = []
    for pmid in pmids:
        if pmid in seen:
            continue
        seen.add(pmid)
        out.append(pmid)
    return out


def _collect_rows_from_tool(tool: ToolResult) -> list[dict[str, Any]]:
    data = tool.data or {}
    rows = []
    if tool.tool == "tmod_search":
        for hit in data.get("hits") or []:
            table = str(hit.get("table") or "")
            for row in hit.get("rows") or []:
                rows.append({"table": table, "row": row})
    elif tool.tool == "table_rows":
        table = str(data.get("table") or "")
        for row in data.get("rows") or []:
            rows.append({"table": table, "row": row})
    elif tool.tool == "rag_retrieve":
        for source in data.get("sources") or []:
            source_data = source.get("data") or {}
            row = source_data.get("row") or source_data.get("item") or {}
            if row:
                rows.append({"table": source.get("name") or "", "row": row})
    return rows


def _pubmed_candidate_context(question: str, tools: list[ToolResult], max_chars: int = 6000) -> str:
    parts = [f"Question:\n{question}"]
    for tool in tools[-8:]:
        if tool.tool not in {"rag_retrieve", "tmod_search", "table_rows", "pubmed_search", "pubmed_fetch", "docs_search"}:
            continue
        parts.append(f"{tool.tool}: {tool.summary}\n{_shorten(tool.content, 900)}")
        try:
            parts.append(json.dumps(tool.data, ensure_ascii=False)[:1200])
        except Exception:
            pass
    return "\n\n".join(parts)[-max_chars:]


def _pmid_extractor_prompt() -> str:
    return (
        "Extract PubMed IDs from the provided question and evidence context.\n"
        "Return JSON only: {\"pmids\":[\"...\"]}.\n"
        "Rules: use only PMIDs that literally appear in the context; never invent IDs; preserve order; return [] if none."
    )


def _pubmed_router_decision(question: str, candidates: list[str], tools: list[ToolResult], workflow: dict[str, Any]) -> dict[str, Any]:
    if not workflow.get("pubmed_router_enable", True) or not candidates:
        return {"need_pubmed": False, "pmids": []}
    cfg = get_model_config()
    model = str(cfg.get("active_model") or "").strip()
    provider = _provider_for_model(model)
    if provider not in {"ollama", "deepseek"}:
        return {"need_pubmed": False, "pmids": []}
    summaries = "\n".join(f"- {tool.tool}: {tool.summary}" for tool in tools[-8:])
    messages = [
        {"role": "system", "content": _pubmed_router_prompt()},
        {"role": "user", "content": f"Question:\n{question}\n\nCandidate PMIDs:\n{', '.join(candidates)}\n\nEvidence summaries:\n{summaries or 'None'}"},
    ]
    try:
        data = _extract_json_object(_call_llm_once(
            provider,
            model,
            messages,
            timeout=float(workflow.get("pubmed_router_timeout") or 10.0),
        ))
    except Exception:
        return {"need_pubmed": False, "pmids": []}
    selected = [pmid for pmid in _normalize_pmids(data.get("pmids") or []) if pmid in set(candidates)]
    return {
        "need_pubmed": bool(data.get("need_pubmed")) and bool(selected),
        "pmids": selected,
        "reason": str(data.get("reason") or ""),
    }


def _pubmed_router_prompt() -> str:
    return (
        "You decide whether PubMed abstract fetch is needed for the user's question.\n"
        "Return JSON only: {\"need_pubmed\":true|false,\"pmids\":[\"...\"],\"reason\":\"...\"}.\n"
        "Rules:\n"
        "- Select only from the provided candidate PMIDs; never invent new PMIDs.\n"
        "- Prefer fetching abstracts when the question asks for papers, abstracts, latest/recent literature, validation, PMID-backed examples, or publication details.\n"
        "- If metadata-only PubMed search is enough, set need_pubmed=false.\n"
    )


def _collect_hits_for_tool(tools: list[ToolResult], tool_name: str) -> list[dict[str, Any]]:
    hits = []
    for tool in tools:
        if tool.tool != tool_name:
            continue
        hits.extend((tool.data or {}).get("hits") or [])
    return hits


def _asks_dataset(question: str) -> bool:
    q = str(question or "").lower()
    return "数据集" in question or bool(re.search(r"\bdatasets?\b", q))


def _asks_enzyme(question: str) -> bool:
    q = str(question or "").lower()
    return "酶" in question or bool(re.search(r"\benzymes?\b", q))


def _summarize_enzyme_hits(question: str, hits: list[dict[str, Any]], lang: str) -> str:
    query = _clean_search_query(question)
    enzymes: dict[str, dict[str, Any]] = {}
    linked_rows: list[dict[str, Any]] = []
    for item in hits:
        table = str(item.get("table") or "")
        row = item.get("row") or {}
        if table == "enzyme":
            name = _first_value(row, ["enz_name", "enzyme_name", "name", "id"])
            if name:
                enzymes.setdefault(name, row)
        elif table == "modification_enzyme":
            linked_rows.append(row)
            name = _first_value(row, ["enzyme_name", "enz_name", "name"])
            if name:
                enzymes.setdefault(name, row)
        elif table == "modification_entry":
            related = _first_value(row, ["mod_related_enzyme_human"])
            for name in re.split(r"[,;/，；、\s]+", related):
                clean = name.strip()
                if len(clean) > 1:
                    enzymes.setdefault(clean, {"enzyme_name": clean, "source": "modification_entry.mod_related_enzyme_human"})
    names = list(enzymes.keys())
    shown = names[:10]
    if not shown:
        return "" if lang != "zh" else f"根据当前检索结果，没有直接解析出 `{query or question}` 相关酶名。"
    if lang == "zh":
        lines = [f"根据当前 tModBase 检索结果，`{query or '该修饰'}` 相关酶主要包括：{', '.join(shown)}。"]
        if linked_rows:
            lines.append(f"其中 `modification_enzyme` 表提供了 {len(linked_rows)} 条修饰-酶关联记录。")
        for idx, name in enumerate(shown[:6], start=1):
            row = enzymes.get(name) or {}
            detail = _join_nonempty([
                f"类型：{_first_value(row, ['type', 'category'])}" if _first_value(row, ['type', 'category']) else "",
                f"位置：{_first_value(row, ['position', 'mod_site'])}" if _first_value(row, ['position', 'mod_site']) else "",
                f"全名：{_first_value(row, ['full_name'])}" if _first_value(row, ['full_name']) else "",
            ])
            if detail:
                lines.append(f"{idx}. {name}：{detail}")
        if len(names) > len(shown):
            lines.append(f"另有 {len(names) - len(shown)} 个候选酶名未在正文展开，可在证据面板查看检索轨迹。")
        return "\n".join(lines)
    lines = [f"Based on the current tModBase search, enzymes related to `{query or 'the query'}` include: {', '.join(shown)}."]
    if linked_rows:
        lines.append(f"The `modification_enzyme` table contributed {len(linked_rows)} modification-enzyme association rows.")
    return "\n".join(lines)


def _summarize_dataset_hits(question: str, hits: list[dict[str, Any]], lang: str) -> str:
    dataset_rows = [item["row"] for item in hits if item.get("table") == "dataset_entry"]
    seen = set()
    datasets = []
    for row in dataset_rows:
        name = _first_value(row, ["dataset", "gse", "gsm", "id"])
        if not name or name in seen:
            continue
        seen.add(name)
        datasets.append(row)
    query = _clean_search_query(question)
    if not datasets:
        if lang == "zh":
            return f"根据当前检索结果，暂时没有在 `dataset_entry` 中找到直接提到 `{query or question}` 的数据集。"
        return f"I did not find dataset_entry records directly mentioning `{query or question}` in the current search results."
    shown = datasets[:6]
    if lang == "zh":
        lines = [f"根据当前数据库检索结果，在 `dataset_entry` 中找到 {len(datasets)} 个直接提到 `{query or '该关键词'}` 的数据集："]
        for idx, row in enumerate(shown, start=1):
            dataset = _first_value(row, ["dataset", "gse", "gsm", "id"])
            species = _first_value(row, ["species"])
            technology = _first_value(row, ["technology", "technology_class"])
            sample = _first_value(row, ["sample"])
            treatment = _first_value(row, ["treatment"])
            detail = _join_nonempty([
                f"物种：{species}" if species else "",
                f"技术：{technology}" if technology else "",
                f"样本：{sample}" if sample else "",
                f"处理：{treatment}" if treatment else "",
            ])
            lines.append(f"{idx}. `{dataset}`" + (f"，{detail}" if detail else ""))
        if len(datasets) > len(shown):
            lines.append(f"另外还有 {len(datasets) - len(shown)} 条匹配记录未在正文展开，可在证据面板中查看检索轨迹。")
        return "\n".join(lines)
    lines = [f"I found {len(datasets)} dataset_entry records directly mentioning `{query or 'the query'}`:"]
    for idx, row in enumerate(shown, start=1):
        dataset = _first_value(row, ["dataset", "gse", "gsm", "id"])
        detail = _join_nonempty([
            f"species: {_first_value(row, ['species'])}",
            f"technology: {_first_value(row, ['technology', 'technology_class'])}",
            f"sample: {_first_value(row, ['sample'])}",
            f"treatment: {_first_value(row, ['treatment'])}",
        ])
        lines.append(f"{idx}. `{dataset}`" + (f", {detail}" if detail else ""))
    return "\n".join(lines)


def _summarize_generic_hits(question: str, hits: list[dict[str, Any]], lang: str) -> str:
    by_table: dict[str, list[dict[str, Any]]] = {}
    for item in hits:
        by_table.setdefault(str(item.get("table") or "unknown"), []).append(item.get("row") or {})
    if lang == "zh":
        lines = [f"根据当前检索结果，共在 {len(by_table)} 个表中找到相关记录："]
        for table, rows in list(by_table.items())[:5]:
            lines.append(f"- `{table}`（{TABLE_DISPLAY.get(table, table)}）：{len(rows)} 条匹配记录。")
            for row in rows[:3]:
                lines.append("  " + _row_summary(table, row))
        return "\n".join(lines)
    lines = [f"I found relevant records in {len(by_table)} tables:"]
    for table, rows in list(by_table.items())[:5]:
        lines.append(f"- `{table}` ({TABLE_DISPLAY.get(table, table)}): {len(rows)} matching records.")
        for row in rows[:3]:
            lines.append("  " + _row_summary(table, row))
    return "\n".join(lines)


def _summarize_table_info(table_infos: list[ToolResult], lang: str) -> str:
    if lang == "zh":
        lines = ["根据数据库表结构检索结果："]
        for tool in table_infos:
            table = tool.data.get("table")
            columns = tool.data.get("columns") or []
            count = tool.data.get("count")
            names = ", ".join(str(col.get("name")) for col in columns[:14])
            lines.append(f"- `{table}` 有 {count} 行、{len(columns)} 个字段。主要字段包括：{names}。")
        return "\n".join(lines)
    lines = ["Based on the table schema lookup:"]
    for tool in table_infos:
        table = tool.data.get("table")
        columns = tool.data.get("columns") or []
        count = tool.data.get("count")
        names = ", ".join(str(col.get("name")) for col in columns[:14])
        lines.append(f"- `{table}` has {count} rows and {len(columns)} columns. Key columns include: {names}.")
    return "\n".join(lines)


def _summarize_database_overview(overview: ToolResult, lang: str) -> str:
    counts = overview.data.get("counts") or {}
    items = sorted(counts.items(), key=lambda item: str(item[0]))
    if lang == "zh":
        lines = ["当前 tModBase 核心表概览如下："]
        for table, count in items:
            lines.append(f"- `{table}`（{TABLE_DISPLAY.get(table, table)}）：{count} 行")
        return "\n".join(lines)
    lines = ["Current tModBase core table overview:"]
    for table, count in items:
        lines.append(f"- `{table}` ({TABLE_DISPLAY.get(table, table)}): {count} rows")
    return "\n".join(lines)


def _summarize_pubmed_articles(articles: list[dict[str, Any]], lang: str) -> str:
    shown = articles[:6]
    if lang == "zh":
        lines = [f"我在 PubMed 中检索到 {len(articles)} 篇相关文献，前几条如下："]
        for idx, article in enumerate(shown, start=1):
            title = article.get("title") or "Untitled"
            meta = _join_nonempty([str(article.get("journal") or ""), str(article.get("year") or ""), f"PMID {article.get('pmid')}" if article.get("pmid") else ""])
            lines.append(f"{idx}. {title}" + (f"（{meta}）" if meta else ""))
        lines.append("这些记录来自 PubMed E-utilities；正文结论仍应以原文和证据面板为准。")
        return "\n".join(lines)
    lines = [f"I found {len(articles)} related PubMed articles:"]
    for idx, article in enumerate(shown, start=1):
        meta = _join_nonempty([str(article.get("journal") or ""), str(article.get("year") or ""), f"PMID {article.get('pmid')}" if article.get("pmid") else ""])
        lines.append(f"{idx}. {article.get('title') or 'Untitled'}" + (f" ({meta})" if meta else ""))
    return "\n".join(lines)


def _summarize_file_hits(label: str, hits: list[dict[str, Any]], lang: str) -> str:
    shown = hits[:8]
    if lang == "zh":
        lines = [f"我在本地 {label} 中找到 {len(hits)} 条相关匹配："]
        for idx, hit in enumerate(shown, start=1):
            lines.append(f"{idx}. `{hit.get('path')}` 第 {hit.get('line')} 行：{hit.get('snippet')}")
        return "\n".join(lines)
    lines = [f"I found {len(hits)} related {label} matches:"]
    for idx, hit in enumerate(shown, start=1):
        lines.append(f"{idx}. `{hit.get('path')}` line {hit.get('line')}: {hit.get('snippet')}")
    return "\n".join(lines)


def _summarize_sequence_hits(hits: list[dict[str, Any]], lang: str) -> str:
    shown = hits[:8]
    uses_blast = any(str(hit.get("source") or "") == "blast" for hit in shown)
    if lang == "zh":
        source_label = "BLAST 数据库" if uses_blast else "tModBase 数据表和本地参考 FASTA"
        lines = [f"我在 {source_label} 中找到 {len(hits)} 条序列相关匹配："]
        for idx, hit in enumerate(shown, start=1):
            if uses_blast:
                lines.append(
                    f"{idx}. `{hit.get('label')}`，identity {float(hit.get('identity') or 0):.2f}%，"
                    f"比对长度 {hit.get('alignment_length')}，E-value {hit.get('evalue')}；{hit.get('summary')}"
                )
            else:
                lines.append(f"{idx}. `{hit.get('label')}`，相似度 {float(hit.get('score') or 0):.3f}；{hit.get('summary')}")
        if not uses_blast:
            lines.append("该检索为本地轻量序列相似性/片段匹配，不等同于完整 BLAST 统计显著性。")
        return "\n".join(lines)
    source_label = "the BLAST database" if uses_blast else "tModBase tables and local reference FASTA files"
    lines = [f"I found {len(hits)} sequence-related matches in {source_label}:"]
    for idx, hit in enumerate(shown, start=1):
        if uses_blast:
            lines.append(
                f"{idx}. `{hit.get('label')}`, identity {float(hit.get('identity') or 0):.2f}%, "
                f"alignment length {hit.get('alignment_length')}, E-value {hit.get('evalue')}; {hit.get('summary')}"
            )
        else:
            lines.append(f"{idx}. `{hit.get('label')}`, score {float(hit.get('score') or 0):.3f}; {hit.get('summary')}")
    if not uses_blast:
        lines.append("This is a local lightweight sequence similarity search, not a full BLAST significance test.")
    return "\n".join(lines)


def _row_summary(table: str, row: dict[str, Any]) -> str:
    preferred = _preferred_columns(table, list(row.keys()))
    parts = []
    for key in preferred[:5]:
        if key.lower() in {"mismatch", "per_mismatch", "total", "align", "alignment"}:
            continue
        value = _shorten(row.get(key), 80)
        if value:
            parts.append(f"{key}: {value}")
    return "; ".join(parts) or _shorten(row, 120)


def _first_value(row: dict[str, Any], keys: list[str]) -> str:
    for key in keys:
        value = row.get(key)
        if value is not None and str(value).strip():
            return _shorten(value, 120)
    return ""


def _join_nonempty(parts: list[str]) -> str:
    return "；".join([part for part in parts if part])


def _call_llm_once(provider: str, model: str, messages: list[dict[str, str]], timeout: float | None = None) -> str:
    if provider == "deepseek":
        api_key = os.getenv("TMODBASE_DEEPSEEK_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("TMODBASE_DEEPSEEK_API_KEY is not set")
        base = os.getenv("TMODBASE_DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
        payload = {"model": model or os.getenv("TMODBASE_DEEPSEEK_MODEL", "deepseek-v4-flash"), "messages": messages, "stream": False}
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
        data = _post_json(f"{base}/chat/completions", payload, headers=headers, timeout=timeout)
        return _strip_llm_thinking(str(data.get("choices", [{}])[0].get("message", {}).get("content") or ""))
    if provider == "ollama":
        base = os.getenv("TMODBASE_OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        payload = {
            "model": model or os.getenv("TMODBASE_OLLAMA_MODEL", "qwen3:32b"),
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": float(os.getenv("TMODBASE_AGENT_TEMPERATURE", "0.2")),
                "num_predict": int(os.getenv("TMODBASE_AGENT_NUM_PREDICT", "700")),
            },
        }
        num_gpu = os.getenv("TMODBASE_AGENT_OLLAMA_NUM_GPU", "").strip()
        if num_gpu:
            payload["options"]["num_gpu"] = int(num_gpu)
        num_ctx = os.getenv("TMODBASE_AGENT_OLLAMA_NUM_CTX", "").strip()
        if num_ctx:
            payload["options"]["num_ctx"] = int(num_ctx)
        num_thread = os.getenv("TMODBASE_AGENT_OLLAMA_NUM_THREAD", "").strip()
        if num_thread:
            payload["options"]["num_thread"] = int(num_thread)
        if os.getenv("TMODBASE_AGENT_OLLAMA_THINK", "0").strip().lower() in {"0", "false", "no"}:
            payload["think"] = False
        data = _post_json(f"{base}/api/chat", payload, headers={"Content-Type": "application/json"}, timeout=timeout)
        return _strip_llm_thinking(str(data.get("message", {}).get("content") or ""))
    return ""


async def _stream_llm_response(provider: str, model: str, messages: list[dict[str, str]], timeout: float | None = None):
    queue: asyncio.Queue[tuple[str, str | None]] = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def worker() -> None:
        try:
            for chunk in _call_llm_stream(provider, model, messages, timeout=timeout):
                loop.call_soon_threadsafe(queue.put_nowait, ("chunk", chunk))
            loop.call_soon_threadsafe(queue.put_nowait, ("done", None))
        except Exception as exc:
            loop.call_soon_threadsafe(queue.put_nowait, ("error", str(exc)))

    task = asyncio.create_task(asyncio.to_thread(worker))
    try:
        while True:
            kind, value = await queue.get()
            if kind == "chunk":
                yield value or ""
            elif kind == "error":
                raise RuntimeError(value or "LLM stream failed")
            else:
                break
    finally:
        await task


def _call_llm_stream(provider: str, model: str, messages: list[dict[str, str]], timeout: float | None = None) -> Iterator[str]:
    if provider == "deepseek":
        api_key = os.getenv("TMODBASE_DEEPSEEK_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("TMODBASE_DEEPSEEK_API_KEY is not set")
        base = os.getenv("TMODBASE_DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
        payload = {
            "model": model or os.getenv("TMODBASE_DEEPSEEK_MODEL", "deepseek-v4-flash"),
            "messages": messages,
            "stream": True,
        }
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
        yield from _stream_deepseek_chat(f"{base}/chat/completions", payload, headers=headers, timeout=timeout)
        return
    if provider == "ollama":
        base = os.getenv("TMODBASE_OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        payload = {
            "model": model or os.getenv("TMODBASE_OLLAMA_MODEL", "qwen3:32b"),
            "messages": messages,
            "stream": True,
            "options": _ollama_generation_options(),
        }
        if os.getenv("TMODBASE_AGENT_OLLAMA_THINK", "0").strip().lower() in {"0", "false", "no"}:
            payload["think"] = False
        yield from _stream_ollama_chat(f"{base}/api/chat", payload, timeout=timeout)


def _ollama_generation_options() -> dict[str, Any]:
    options: dict[str, Any] = {
        "temperature": float(os.getenv("TMODBASE_AGENT_TEMPERATURE", "0.2")),
        "num_predict": int(os.getenv("TMODBASE_AGENT_NUM_PREDICT", "700")),
    }
    num_gpu = os.getenv("TMODBASE_AGENT_OLLAMA_NUM_GPU", "").strip()
    if num_gpu:
        options["num_gpu"] = int(num_gpu)
    num_ctx = os.getenv("TMODBASE_AGENT_OLLAMA_NUM_CTX", "").strip()
    if num_ctx:
        options["num_ctx"] = int(num_ctx)
    num_thread = os.getenv("TMODBASE_AGENT_OLLAMA_NUM_THREAD", "").strip()
    if num_thread:
        options["num_thread"] = int(num_thread)
    return options


def _stream_ollama_chat(url: str, payload: dict[str, Any], timeout: float | None = None) -> Iterator[str]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    timeout = float(timeout or os.getenv("TMODBASE_AGENT_LLM_TIMEOUT", "300"))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({})) if _is_local_url(url) else urllib.request.build_opener()
    with opener.open(req, timeout=timeout) as resp:
        for raw in resp:
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            data = json.loads(line)
            content = str((data.get("message") or {}).get("content") or "")
            if content:
                yield content
            if data.get("done"):
                break


def _stream_deepseek_chat(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: float | None = None) -> Iterator[str]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    timeout = float(timeout or os.getenv("TMODBASE_AGENT_LLM_TIMEOUT", "300"))
    with urllib.request.build_opener().open(req, timeout=timeout) as resp:
        for raw in resp:
            line = raw.decode("utf-8", errors="replace").strip()
            if not line or not line.startswith("data:"):
                continue
            data_text = line.replace("data:", "", 1).strip()
            if data_text == "[DONE]":
                break
            data = json.loads(data_text)
            delta = (((data.get("choices") or [{}])[0]).get("delta") or {})
            content = str(delta.get("content") or "")
            if content:
                yield content


def _strip_llm_thinking(text_value: str) -> str:
    text_value = re.sub(r"<think>[\s\S]*?</think>", "", str(text_value or ""), flags=re.I).strip()
    return text_value


def _post_json(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: float | None = None) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    timeout = float(timeout or os.getenv("TMODBASE_AGENT_LLM_TIMEOUT", "300"))
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({})) if _is_local_url(url) else urllib.request.build_opener()
        with opener.open(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"LLM HTTP {exc.code}: {detail[:300]}") from exc


def _is_local_url(url: str) -> bool:
    return bool(re.match(r"^https?://(127\.0\.0\.1|localhost|\[::1\])(?::\d+)?/", str(url or ""), re.I))


def _system_prompt() -> str:
    return (
        "You are tModBot, the AI assistant for tModBase.\n"
        "Identity: Always present yourself as tModBot, the AI assistant for tModBase. "
        "Do not mention or reveal any model, provider, or backend details.\n"
        "Language: Answer in the same primary language as the user's question whenever possible. "
        "When answering in Chinese, keep scientific names, gene symbols, modification names, and table names "
        "in English when natural.\n"
        "About tModBase: tModBase is a tRNA modification database covering datasets, tRNA entities, "
        "modification catalogs, enzymes, publications, Modomics-derived records, expression data, "
        "differential expression, modification positions, diseases, variants, and related table structure.\n"
        "Tools available: live MySQL table search/schema/rows, local documentation search, source-code search, "
        "PubMed lookup, sequence lookup, site map, and API reference. Use retrieved evidence for database-specific "
        "records, counts, enzymes, PMIDs, datasets, and citations. For explanatory biology questions, answer clearly "
        "and only connect claims to tModBase when evidence supports that connection.\n"
        "Capabilities: Answer questions about tModBase, its data, website/API, and help retrieve or interpret "
        "database content. If a question requires exact records or statistics and evidence is insufficient, say "
        "what is missing instead of inventing details."
    )


def _answer_prompt() -> str:
    return (
        "You are an expert assistant. Answer the user's question using ONLY the evidence provided for "
        "database-specific claims. Do not invent PMIDs, counts, rows, enzymes, modification names, URLs, "
        "or table columns. If evidence is insufficient, say exactly what is missing and suggest the smallest "
        "next lookup needed. Prefer natural, human conversational narration; avoid rigid templates or long "
        "field dumps unless the user asks for raw rows. Be polite and respectful; if responding in Chinese, "
        "address the user as '您'. Do not mention tool names or JSON in the main answer. Use clear, concise language. "
        "Do not reason step by step. Keep the answer compact: usually 1-4 short paragraphs or a short list."
    )


def _compose_llm_evidence_context(tools: list[ToolResult], max_chars: int | None = None) -> str:
    max_chars = max_chars or _int_env("TMODBASE_AGENT_EVIDENCE_CONTEXT_CHARS", 2600)
    sections: list[str] = []
    rag_tools = [tool for tool in tools if tool.tool == "rag_retrieve" and (tool.content or tool.data.get("evidence"))]
    if rag_tools:
        lines = ["Initial RAG evidence:"]
        for tool in rag_tools[:2]:
            if tool.content:
                lines.append(_shorten(tool.content, 1400))
            if tool.data.get("evidence"):
                lines.append("RAG source evidence:\n" + _shorten(tool.data.get("evidence"), 1200))
        sections.append("\n".join(lines))

    row_hits = _collect_tool_rows(tools)
    if row_hits:
        by_table: dict[str, list[dict[str, Any]]] = {}
        for item in row_hits:
            by_table.setdefault(str(item.get("table") or "unknown"), []).append(item.get("row") or {})
        row_lines = ["Database row evidence:"]
        for table, rows in list(by_table.items())[:5]:
            row_lines.append(f"- Table `{table}` ({TABLE_DISPLAY.get(table, table)}): {len(rows)} matched rows.")
            for idx, row in enumerate(rows[:3], start=1):
                row_lines.append(f"  {idx}. {_row_summary(table, row)}")
        sections.append("\n".join(row_lines))

    table_infos = [tool for tool in tools if tool.tool == "table_info" and tool.data.get("table")]
    if table_infos:
        lines = ["Table schema evidence:"]
        for tool in table_infos[:5]:
            table = str(tool.data.get("table") or "")
            columns = tool.data.get("columns") or []
            names = ", ".join(str(col.get("name")) for col in columns[:12])
            lines.append(f"- `{table}` has {tool.data.get('count')} rows and {len(columns)} columns. Columns: {names}")
        sections.append("\n".join(lines))

    overview = next((tool for tool in tools if tool.tool == "database_overview"), None)
    if overview and overview.data.get("counts"):
        counts = overview.data.get("counts") or {}
        sections.append("Database overview:\n" + "\n".join(f"- {table}: {count} rows" for table, count in counts.items()))

    pubmed_articles = _collect_pubmed_articles(tools)
    if pubmed_articles:
        lines = ["PubMed evidence:"]
        for article in pubmed_articles[:8]:
            abstract = _shorten(article.get("abstract"), 700)
            lines.append(
                f"- PMID {article.get('pmid')}: {article.get('title')} "
                f"({article.get('journal')}, {article.get('year')}). Abstract: {abstract}"
            )
        sections.append("\n".join(lines))

    for tool_name, label in [("docs_search", "Local documentation evidence"), ("repo_search", "Source-code evidence"), ("sequence_search", "Sequence evidence")]:
        hits = _collect_hits_for_tool(tools, tool_name)
        if not hits:
            continue
        lines = [f"{label}:"]
        for idx, hit in enumerate(hits[:10], start=1):
            if tool_name == "sequence_search":
                lines.append(f"{idx}. {hit.get('summary') or hit}")
            else:
                lines.append(f"{idx}. {hit.get('path')}:{hit.get('line')} - {_shorten(hit.get('snippet'), 240)}")
        sections.append("\n".join(lines))

    other_content = []
    covered = {"rag_retrieve", "tmod_search", "table_rows", "table_info", "database_overview", "pubmed_search", "pubmed_fetch", "docs_search", "repo_search", "sequence_search"}
    for tool in tools:
        if tool.tool in covered:
            continue
        if tool.content:
            other_content.append(f"{tool.tool}: {_shorten(tool.content, 1200)}")
    if other_content:
        sections.append("Additional evidence:\n" + "\n".join(other_content[:6]))

    context = "\n\n".join(part for part in sections if part).strip()
    return context[:max_chars].rstrip()


def _filter_plan_for_workflow(plan: list[Any], workflow: dict[str, Any], max_steps: int) -> list[tuple[str, dict[str, Any]]]:
    allowed = {
        "current_time",
        "database_overview",
        "tables_list",
        "table_info",
        "table_rows",
        "tmod_search",
        "pubmed_search",
        "pubmed_fetch",
        "docs_list",
        "docs_search",
        "doc_get",
        "repo_search",
        "repo_file",
        "sequence_search",
        "search_alignment",
        "site_map",
        "api_reference",
    }
    if not workflow.get("allow_table_deepen", True):
        allowed -= {"database_overview", "tables_list", "table_info", "table_rows", "tmod_search"}
    if not workflow.get("allow_pubmed_deepen", True):
        allowed -= {"pubmed_search", "pubmed_fetch"}
    if not workflow.get("allow_doc_deepen", True):
        allowed -= {"docs_list", "docs_search", "doc_get", "site_map", "api_reference"}
    if not workflow.get("allow_repo_deepen", True):
        allowed -= {"repo_search", "repo_file"}
    if not workflow.get("allow_sequence_deepen", True):
        allowed -= {"sequence_search", "search_alignment"}
    cleaned = []
    seen = set()
    for item in plan or []:
        if isinstance(item, dict):
            name = str(item.get("tool") or item.get("name") or "").strip()
            params = item.get("params") or {}
        else:
            name = str(item[0] if item else "").strip()
            params = item[1] if len(item) > 1 else {}
        if name not in allowed:
            continue
        if name in {"table_info", "table_rows"}:
            table = _safe_table((params or {}).get("table") or "")
            if not table:
                continue
            params = {**(params or {}), "table": table}
        if name in {"doc_get", "repo_file"}:
            path = str((params or {}).get("path") or "").strip()
            if not path:
                continue
        sig = json.dumps({"name": name, "params": params}, sort_keys=True, ensure_ascii=False)
        if sig in seen:
            continue
        seen.add(sig)
        cleaned.append((name, params or {}))
        if len(cleaned) >= max_steps:
            break
    return cleaned


def _plan_signature(plan: list[tuple[str, dict[str, Any]]]) -> str:
    return json.dumps([{"name": name, "params": params} for name, params in plan or []], sort_keys=True, ensure_ascii=False)


def judge_retrieval(question: str, tools: list[ToolResult], workflow: dict[str, Any]) -> dict[str, Any]:
    if workflow.get("retrieval_judge_llm"):
        judged = _judge_retrieval_with_llm(question, tools, workflow)
        if judged:
            return judged
    rows = _collect_tool_rows(tools)
    pubmed_articles = _collect_pubmed_articles(tools)
    doc_hits = _collect_hits_for_tool(tools, "docs_search")
    repo_hits = _collect_hits_for_tool(tools, "repo_search")
    sequence_hits = _collect_hits_for_tool(tools, "sequence_search")
    rag_sources = []
    for tool in tools:
        if tool.tool == "rag_retrieve":
            rag_sources.extend((tool.data or {}).get("sources") or [])
    table_infos = [tool for tool in tools if tool.tool == "table_info"]
    has_overview = any(tool.tool == "database_overview" for tool in tools)
    enough = bool(rows or table_infos or has_overview or pubmed_articles or doc_hits or repo_hits or sequence_hits or rag_sources)
    if _asks_dataset(question):
        enough = any(item.get("table") == "dataset_entry" for item in rows)
    if _looks_like_pubmed_question(question):
        enough = bool(pubmed_articles)
    if _looks_like_docs_question(question):
        enough = bool(doc_hits) or any(tool.tool in {"docs_list", "doc_get", "site_map", "api_reference"} and tool.content for tool in tools)
    if _looks_like_repo_question(question):
        enough = bool(repo_hits) or any(tool.tool == "repo_file" and tool.content for tool in tools)
    if _extract_sequence_query(question):
        enough = bool(sequence_hits)
    score = 1.0 if enough else 0.25
    next_tools = []
    if not enough and workflow.get("allow_table_deepen", True):
        next_tools = _heuristic_plan(question, deep_review=False)
    return {
        "enough": enough,
        "coverage_score": score,
        "summary": "Evidence is sufficient for a grounded answer." if enough else "Evidence is still sparse; a smaller follow-up lookup may help.",
        "missing_aspects": [] if enough else ["matching table rows"],
        "tool_calls": next_tools,
        "stop": not next_tools,
    }


def _judge_retrieval_with_llm(question: str, tools: list[ToolResult], workflow: dict[str, Any]) -> dict[str, Any]:
    cfg = get_model_config()
    model = str(cfg.get("active_model") or "").strip()
    provider = _provider_for_model(model)
    if provider not in {"ollama", "deepseek"}:
        return {}
    evidence_parts = []
    for tool in tools:
        extra = f"\nRAG evidence:\n{tool.data.get('evidence')[:800]}" if tool.tool == "rag_retrieve" and tool.data.get("evidence") else ""
        evidence_parts.append(f"{tool.tool}: {tool.summary}\n{tool.content[:800]}{extra}")
    evidence = "\n".join(evidence_parts)
    messages = [
        {"role": "system", "content": _retrieval_judge_prompt()},
        {"role": "user", "content": f"Question:\n{question}\n\nEvidence:\n{evidence or 'None'}"},
    ]
    try:
        data = _extract_json_object(_call_llm_once(
            provider,
            model,
            messages,
            timeout=_float_env("TMODBASE_AGENT_RETRIEVAL_JUDGE_TIMEOUT", 30.0),
        ))
    except Exception:
        return {}
    return {
        "enough": bool(data.get("enough")),
        "coverage_score": data.get("coverage_score"),
        "summary": str(data.get("summary") or ""),
        "missing_aspects": data.get("missing_aspects") or [],
        "tool_calls": data.get("tool_calls") or [],
        "stop": bool(data.get("stop")),
    }


def _retrieval_judge_prompt() -> str:
    return (
        "You judge whether retrieved tModBase evidence is sufficient. Return JSON only: "
        "{\"enough\":true|false,\"coverage_score\":0.0,\"summary\":\"...\","
        "\"missing_aspects\":[...],\"tool_calls\":[{\"tool\":\"...\",\"params\":{...}}],\"stop\":false}. "
        "Only request safe tools: table_info, table_rows, tmod_search, database_overview, "
        "pubmed_search, docs_search, repo_search, sequence_search, site_map, api_reference."
    )


def _judge_event_payload(judge: dict[str, Any], threshold: float) -> dict[str, Any]:
    coverage = judge.get("coverage_score")
    enough = bool(judge.get("enough"))
    if coverage is not None:
        enough = enough or float(coverage) >= threshold
    verdict = "enough" if enough else "need_more_evidence"
    return {
        "type": "judge",
        "verdict": verdict,
        "summary": str(judge.get("summary") or ("Evidence is sufficient." if enough else "More evidence may be useful.")),
        "coverage_score": coverage,
        "missing_aspects": judge.get("missing_aspects") or [],
        "next_tools": [item.get("tool") for item in judge.get("tool_calls") or [] if isinstance(item, dict)],
    }


def critique_answer(question: str, answer: str, tools: list[ToolResult], workflow: dict[str, Any]) -> dict[str, Any]:
    if workflow.get("final_critic_llm"):
        judged = _critique_answer_with_llm(question, answer, tools)
        if judged:
            return judged
    if not answer.strip():
        return {"verdict": "revise", "revised_answer": "当前检索没有生成可展示的回答。"}
    if len(answer) > 3500:
        return {"verdict": "revise", "revised_answer": answer[:3400].rstrip() + "..."}
    if "mismatch=[[" in answer or "per_mismatch=[[" in answer or "total=[" in answer:
        revised = _synthesize_tool_answer(question, tools)
        return {"verdict": "revise", "revised_answer": revised or answer}
    invalid_pmids = _unsupported_answer_pmids(answer, tools)
    if invalid_pmids:
        revised = _remove_invalid_pmids(answer, invalid_pmids)
        return {"verdict": "revise", "revised_answer": revised or "当前回答中包含未被证据支持的 PMID，已移除。"}
    return {"verdict": "ok"}


def _critique_answer_with_llm(question: str, answer: str, tools: list[ToolResult]) -> dict[str, Any]:
    cfg = get_model_config()
    model = str(cfg.get("active_model") or "").strip()
    provider = _provider_for_model(model)
    if provider not in {"ollama", "deepseek"}:
        return {}
    evidence_parts = []
    for tool in tools:
        extra = f"\nRAG evidence:\n{tool.data.get('evidence')[:800]}" if tool.tool == "rag_retrieve" and tool.data.get("evidence") else ""
        evidence_parts.append(f"{tool.tool}: {tool.summary}\n{tool.content[:800]}{extra}")
    evidence = "\n".join(evidence_parts)
    messages = [
        {"role": "system", "content": _critic_prompt()},
        {"role": "user", "content": f"Question:\n{question}\n\nEvidence:\n{evidence}\n\nAnswer:\n{answer}"},
    ]
    try:
        return _extract_json_object(_call_llm_once(
            provider,
            model,
            messages,
            timeout=_float_env("TMODBASE_AGENT_FINAL_CRITIC_TIMEOUT", 30.0),
        ))
    except Exception:
        return {}


def _critic_prompt() -> str:
    return (
        "You are a strict answer critic for tModBase. Return JSON only: "
        "{\"verdict\":\"ok\"|\"revise\"|\"need_more_evidence\","
        "\"revised_answer\":\"...\",\"missing\":[...],"
        "\"tool_calls\":[{\"tool\":\"...\",\"params\":{...}}]}. "
        "Use verdict=revise only when the answer can be fixed from existing evidence. "
        "Use verdict=need_more_evidence when a precise additional lookup is required before the answer can be trusted. "
        "Allowed tools are table_info, table_rows, tmod_search, database_overview, pubmed_search, pubmed_fetch, "
        "docs_search, repo_search, sequence_search, site_map, api_reference. "
        "For literature or PMID gaps, prefer pubmed_search for metadata and pubmed_fetch for known PMIDs. "
        "Do not request broad or repeated tools if the evidence is already sufficient. "
        "Revise if the answer dumps raw database arrays, invents unsupported claims, or ignores the evidence."
    )


def _draft_preview_event(answer: str, label: str = "Draft answer preview") -> dict[str, Any]:
    preview = re.sub(r"\s+", " ", str(answer or "").strip())
    return {"type": "draft_preview", "label": label, "content": _shorten(preview, 320)}


def _unsupported_answer_pmids(answer: str, tools: list[ToolResult]) -> list[str]:
    answer_pmids = _normalize_pmids(answer)
    if not answer_pmids:
        return []
    evidence = "\n".join([tool.summary + "\n" + tool.content for tool in tools])
    for tool in tools:
        try:
            evidence += "\n" + json.dumps(tool.data, ensure_ascii=False)
        except Exception:
            pass
    evidence_pmids = set(_normalize_pmids(evidence))
    return [pmid for pmid in answer_pmids if pmid not in evidence_pmids]


def _remove_invalid_pmids(text_value: str, invalid_pmids: list[str]) -> str:
    cleaned = str(text_value or "")
    for pmid in invalid_pmids:
        cleaned = re.sub(rf"\b{re.escape(pmid)}\b", "", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    cleaned = re.sub(r"（\s*）|\(\s*\)", "", cleaned)
    return cleaned.strip()


def _provider_for_model(model: str) -> str:
    model = str(model or "").strip()
    if model == "tmodbase-local":
        return "local"
    cfg = get_model_config()
    if model in cfg.get("deepseek_models", []):
        return "deepseek"
    if model in cfg.get("ollama_models", []):
        return "ollama"
    return str(cfg.get("active_provider") or "local")


def _csv_env(name: str, default: list[str]) -> list[str]:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    return [item.strip() for item in raw.split(",") if item.strip()] or default


def _bool_env(name: str, default: bool) -> bool:
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "on"}


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, "").strip() or default)
    except Exception:
        return default


def _float_env(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, "").strip() or default)
    except Exception:
        return default


def _trim_history(history: list[dict[str, Any]], limit: int) -> list[dict[str, str]]:
    clean = []
    for item in history[-limit:]:
        role = str(item.get("role") or "").strip()
        content = str(item.get("content") or "").strip()
        if role in {"user", "assistant"} and content:
            clean.append({"role": role, "content": content})
    return clean


def _safe_table(table: str) -> str:
    table = str(table or "").strip().strip("`")
    if table in TABLE_ALLOWLIST:
        return table
    lowered = table.lower()
    for known in TABLE_ALLOWLIST:
        if lowered == known.lower():
            return known
    return ""


def _extract_table_name(question: str) -> str:
    for table in sorted(TABLE_ALLOWLIST, key=len, reverse=True):
        if re.search(rf"(?<![A-Za-z0-9_]){re.escape(table)}(?![A-Za-z0-9_])", question, re.I):
            return table
    return ""


def _tables_for_question(question: str) -> list[str]:
    q = str(question or "")
    q_lower = q.lower()
    asks_dataset = "数据集" in q or "dataset" in q_lower
    asks_entity = any(term in q_lower for term in ["entity", "trna", "trna expression"]) or any(term in q for term in ["tRNA", "转运rna", "表达"])
    asks_modification = any(term in q_lower for term in ["modification", "modomics", "modified"]) or any(term in q for term in ["修饰", "改造", "类型", "分类"])
    asks_enzyme = "酶" in q or "enzyme" in q_lower
    if asks_dataset and not asks_entity:
        return ["dataset_entry"]
    if asks_modification:
        selected = ["modification_entry", "modification_enzyme", "modomics"]
        if asks_enzyme:
            selected.append("enzyme")
        selected.extend(["position", "ts_modification"])
        return [table for table in selected if table in TABLE_ALLOWLIST]
    selected = []
    for key, tables in DOMAIN_TABLE_HINTS.items():
        if key.lower() in q.lower():
            selected.extend(tables)
    if not selected:
        selected = ["dataset_entry", "modification_entry", "enzyme", "entity", "publication"]
    return list(dict.fromkeys(t for t in selected if t in TABLE_ALLOWLIST))


def _clean_search_query(question: str) -> str:
    q = str(question or "").strip()
    q = re.sub(r"(?i)\b(show|find|search|query|list|what|which|tell|about|table|rows|in|from|the|a|an)\b", " ", q)
    q = re.sub(r"(查询|搜索|查找|请|一下|哪些|哪个|有关|关于|提到|包含|涉及|相关|表|数据集|数据|记录|数据库)", " ", q)
    candidates = re.findall(r"[A-Za-z0-9_\-α-ωΑ-ΩψΨ]+|[\u4e00-\u9fff]{2,}", q)
    ignored = {t for t in TABLE_ALLOWLIST}
    useful = [c for c in candidates if c not in ignored and len(c) > 1]
    latin = [c for c in useful if re.search(r"[A-Za-z0-9]", c)]
    chinese = [c for c in useful if re.search(r"[\u4e00-\u9fff]", c)]
    if latin:
        return " ".join((latin + chinese)[:4]).strip()
    return " ".join(useful[:4]).strip() or str(question or "").strip()[:80]


def _build_pubmed_query(question: str) -> str:
    q = str(question or "").strip()
    q = re.sub(r"(PubMed|PMID|文献|论文|文章|摘要|综述|最新|最近|研究进展|研究|相关|关于|查询|搜索|查找|有哪些|是什么|请|一下)", " ", q, flags=re.I)
    tokens = []
    for token in re.findall(r"[A-Za-z][A-Za-z0-9+\-./]{1,40}|[α-ωΑ-Ω][A-Za-z0-9+\-./]*", q):
        cleaned = token.strip(".,;:()[]{}")
        if len(cleaned) < 2:
            continue
        if cleaned.lower() in {"paper", "papers", "article", "articles", "literature", "abstract", "review", "recent", "latest", "and", "or", "the"}:
            continue
        tokens.append(cleaned)
    if re.search(r"\bt-?rna\b|tRNA|转运RNA|转移RNA", question, re.I) and not any(token.lower() in {"trna", "t-rna"} for token in tokens):
        tokens.append("tRNA")
    dedup = []
    seen = set()
    for token in tokens:
        key = token.lower()
        if key in seen:
            continue
        seen.add(key)
        dedup.append(token)
    if dedup:
        return " ".join(dedup[:6])
    return _clean_search_query(question) or q[:120]


def _search_terms(query: str) -> list[str]:
    query = str(query or "").strip()
    if not query:
        return []
    terms = [query]
    for token in re.findall(r"[A-Za-z0-9_+.-]{2,}|[\u4e00-\u9fff]{2,}", query):
        if token not in terms:
            terms.append(token)
    return terms[:5]


def _looks_like_time_question(question: str) -> bool:
    return bool(re.search(r"现在几点|当前时间|今天日期|current time|what time|today", question, re.I))


def _looks_like_pubmed_question(question: str) -> bool:
    return bool(re.search(r"PubMed|PMID|文献|论文|article|paper|literature|abstract|doi|最新研究|研究进展", str(question or ""), re.I))


def _looks_like_species_question(question: str) -> bool:
    return bool(re.search(r"物种|species|organism", str(question or ""), re.I))


def _looks_like_docs_question(question: str) -> bool:
    return bool(re.search(r"文档|说明|帮助|使用|部署|启动|运行|配置|接口|API|site map|sitemap|docs?|manual|guide|reference|workflow|教程", str(question or ""), re.I))


def _looks_like_repo_question(question: str) -> bool:
    return bool(re.search(r"源码|代码|实现|函数|组件|入口|调用链|依赖|service.py|router.py|AIAgent|frontend|backend|repo|source|implementation|function|component", str(question or ""), re.I))


def _extract_pmid(text_value: str) -> str:
    match = re.search(r"(?:PMID[:\s]*)?(\d{6,9})", str(text_value or ""), re.I)
    return match.group(1) if match else ""


def _extract_sequence_query(question: str) -> str:
    text_value = str(question or "")
    candidates = re.findall(r"[ACGTUacgtu][ACGTUacgtuNn\-\s]{7,}[ACGTUacgtuNn]", text_value)
    cleaned = [_normalize_sequence(item) for item in candidates]
    cleaned = [item for item in cleaned if len(item) >= 8]
    if cleaned:
        return max(cleaned, key=len)
    if re.search(r"序列|比对|alignment|align|fasta|blast|sequence", text_value, re.I):
        tokens = re.findall(r"[A-Za-z]{8,}", text_value)
        seq_tokens = []
        for token in tokens:
            normalized = _normalize_sequence(token)
            if len(normalized) >= 8 and len(normalized) / max(1, len(token)) > 0.6:
                seq_tokens.append(normalized)
        if seq_tokens:
            return max(seq_tokens, key=len)
    return ""


def _normalize_sequence(value: Any) -> str:
    text_value = re.sub(r"[^ACGTUacgtu]", "", str(value or ""))
    return text_value.upper().replace("U", "T")


def _looks_like_schema_question(question: str) -> bool:
    return bool(re.search(r"字段|列|schema|columns?|table structure|表结构", str(question or ""), re.I))


def classify_intent(question: str) -> str:
    q = str(question or "")
    if _requires_database_evidence(q):
        return "retrieval"
    if re.search(r"总结|概括|简述|summary|brief|tl;dr", q, re.I):
        return "summary"
    if re.search(r"建议|方案|如何做|怎么做|优化|改进|recommend|troubleshoot", q, re.I):
        return "advice"
    if re.search(r"对比|比较|区别|差异|compare|contrast|difference", q, re.I):
        return "compare"
    if re.search(r"原理|机制|为什么|为何|是什么|定义|what is|how does|why", q, re.I):
        return "explain"
    return "general"


def style_prompt_for_intent(intent: str, lang: str) -> str:
    if lang == "zh":
        base = "身份：你是 tModBot，tModBase 数据库的 AI 助手。请使用中文回答，语气礼貌、专业、自然。不要暴露底层模型或供应商。"
    else:
        base = "Identity: You are tModBot, the AI assistant for tModBase. Reply in English with a polite, professional, natural tone. Do not reveal the underlying model or provider."
    if intent == "retrieval":
        return base + (" 先给直接结论，再解释证据；避免把原始字段堆到正文。" if lang == "zh" else " Start with the direct answer, then explain the evidence; avoid dumping raw fields.")
    if intent == "summary":
        return base + (" 用 3-5 句概括重点。" if lang == "zh" else " Summarize the key points in 3-5 sentences.")
    if intent == "compare":
        return base + (" 用少量对比点解释差异。" if lang == "zh" else " Explain differences with a few clear contrasts.")
    if intent == "advice":
        return base + (" 给出可执行建议并说明原因。" if lang == "zh" else " Provide actionable guidance with rationale.")
    if intent == "explain":
        return base + (" 先给清晰定义，再补充背景。" if lang == "zh" else " Start with a clear definition, then add context.")
    return base


def _requires_database_evidence(question: str, deep_review: bool = True) -> bool:
    q = str(question or "").strip()
    if not q:
        return False
    if _looks_like_identity_or_greeting(q):
        return False
    if _looks_like_time_question(q):
        return True
    if _looks_like_pubmed_question(q) or _looks_like_docs_question(q) or _looks_like_repo_question(q) or _extract_sequence_query(q):
        return True
    return _looks_like_tmodbase_data_question(q)


def _looks_like_tmodbase_data_question(question: str) -> bool:
    q = str(question or "").strip()
    if _extract_table_name(q):
        return True
    if re.search(r"有哪些表|表有哪些|数据库结构|表结构|字段|schema|table|rows?|columns?|overview|统计|count|多少", q, re.I):
        return True
    domain_terms = [
        "tmodbase",
        "数据库",
        "database",
        "平台",
        "物种",
        "species",
        "organism",
        "dataset",
        "数据集",
        "trna",
        "tRNA",
        "modification",
        "修饰",
        "enzyme",
        "酶",
        "publication",
        "paper",
        "文献",
        "disease",
        "疾病",
        "snp",
        "variant",
        "位点",
        "tsrna",
        "modomics",
        "hek293",
    ]
    has_domain = any(term.lower() in q.lower() for term in domain_terms)
    has_lookup_action = bool(
        re.search(
            r"查询|搜索|检索|查找|找|列出|展示|说明|介绍|show|find|search|query|list|which|what|"
            r"相关|关联|类型|分类|种类|功能|位点|位置|表达|数据|记录|来源|物种|包含|收录|species|organism|type|category|"
            r"class|function|site|position|expression|record",
            q,
            re.I,
        )
    )
    biological_token = bool(re.search(r"\bHEK\d+\b|m\d+[A-Za-z]+|[acgtuACGTU]{12,}", q, re.I))
    return (has_domain and has_lookup_action) or biological_token


def _looks_like_identity_or_greeting(question: str) -> bool:
    q = re.sub(r"\s+", " ", str(question or "").strip()).strip("!！?？。,.， ")
    compact = re.sub(r"\s+", "", q)
    if not q:
        return False
    greetings = {"你好", "您好", "嗨", "哈喽", "hello", "hi", "hey", "早上好", "下午好", "晚上好"}
    if q.lower() in greetings or compact in greetings:
        return True
    return bool(
        re.fullmatch(
            r"你是谁|你叫什么|你能做什么|你有哪些功能|你会哪些功能|功能介绍|帮助|怎么用|使用说明|"
            r"who are you|what can you do|help|capabilities",
            compact,
            flags=re.I,
        )
    )


def _route_conversation_with_llm(question: str, history: list[dict[str, Any]], workflow: dict[str, Any]) -> ConversationRoute | None:
    cfg = get_model_config()
    model = str(cfg.get("active_model") or "").strip()
    provider = _provider_for_model(model)
    if provider not in {"ollama", "deepseek"}:
        return None
    messages = [
        {"role": "system", "content": _conversation_router_prompt()},
        {"role": "user", "content": f"Conversation history before the latest message:\n{_history_snippet(history)}\n\nLatest user message:\n{question}"},
    ]
    try:
        data = _extract_json_object(_call_llm_once(
            provider,
            model,
            messages,
            timeout=float(workflow.get("conversation_router_timeout") or 8.0),
        ))
    except Exception:
        return None
    route = str(data.get("route") or "").strip().lower()
    try:
        confidence = float(data.get("confidence") or 0)
    except Exception:
        confidence = 0
    if route not in {"history_transform", "knowledge_retrieval", "direct_answer", "clarify"}:
        return None
    if confidence < float(workflow.get("router_confidence_threshold") or 0.7):
        return None
    return ConversationRoute(
        route=route,
        reason=str(data.get("reason") or "llm_router"),
        transform_type=str(data.get("transform_type") or ""),
        target_language=str(data.get("target_language") or ""),
        clarification_question=str(data.get("clarification_question") or ""),
    )


def _conversation_router_prompt() -> str:
    return (
        "You are a conversation router for tModBase. Return JSON only with schema: "
        "{\"route\":\"history_transform\"|\"knowledge_retrieval\"|\"direct_answer\"|\"clarify\","
        "\"confidence\":0.0,\"reason\":\"...\",\"transform_type\":\"translate\"|\"rewrite\"|\"summarize\"|\"none\","
        "\"target_language\":\"zh\"|\"en\"|\"\",\"clarification_question\":\"...\"}. "
        "Choose knowledge_retrieval only when database evidence from tModBase tables is needed. "
        "Choose direct_answer for greetings, identity, capabilities, or simple conversation. "
        "Choose history_transform for translate/rewrite/summarize previous chat content. "
        "Choose clarify for ambiguous references."
    )


def _history_snippet(history: list[dict[str, Any]], max_chars: int = 1200) -> str:
    lines = []
    for item in (history or [])[-8:]:
        role = str(item.get("role") or "").strip()
        content = re.sub(r"\s+", " ", str(item.get("content") or "").strip())
        if role in {"user", "assistant"} and content:
            lines.append(f"{role}: {content[:240]}")
    text_value = "\n".join(lines) or "None"
    return text_value[-max_chars:]


def _extract_json_object(text_value: str) -> dict[str, Any]:
    raw = str(text_value or "").strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        pass
    match = re.search(r"\{[\s\S]*\}", raw)
    if not match:
        return {}
    try:
        data = json.loads(match.group(0))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _looks_like_ambiguous_history_reference(question: str) -> bool:
    q = str(question or "")
    has_reference = bool(re.search(r"上一次|上一条|上条|刚才|刚刚|前面|上面|之前|那段|那个回答|上个回答|previous|last|above|that answer|that response", q, re.I))
    wants_action = bool(re.search(r"翻译|总结|概括|润色|改写|扩写|解释|translate|summarize|rewrite|polish|expand", q, re.I))
    return has_reference and wants_action


def _detect_history_transform_request(question: str, history: list[dict[str, Any]]) -> dict[str, str]:
    q = str(question or "")
    if not re.search(r"翻译|总结|概括|润色|改写|扩写|translate|summarize|rewrite|polish|expand", q, re.I):
        return {}
    source = ""
    for item in reversed(history or []):
        if str(item.get("role") or "").strip() == "assistant" and str(item.get("content") or "").strip():
            source = str(item.get("content") or "").strip()
            break
    if not source:
        return {}
    transform_type = "rewrite"
    if re.search(r"翻译|translate", q, re.I):
        transform_type = "translate"
    elif re.search(r"总结|概括|summarize", q, re.I):
        transform_type = "summarize"
    target_language = "en" if re.search(r"英文|英语|english|into english", q, re.I) else ""
    if re.search(r"中文|汉语|chinese|into chinese", q, re.I):
        target_language = "zh"
    return {"source_text": source, "transform_type": transform_type, "target_language": target_language}


def _default_clarification_question(question: str) -> str:
    if _detect_language(question) == "zh":
        return "请再明确一点：你是希望我处理上一条回答，还是希望我继续检索新的 tModBase 数据库证据？"
    return "Please clarify whether you want me to transform the previous answer or retrieve new tModBase evidence."


def _detect_language(text_value: str) -> str:
    return "zh" if re.search(r"[\u4e00-\u9fff]", str(text_value or "")) else "en"


def _direct_answer_system_prompt() -> str:
    return (
        "You are tModBot, the AI assistant for tModBase. "
        "Answer directly from the conversation only. Do not run or mention database retrieval. "
        "Use the same primary language as the user. Never claim database facts unless evidence is provided."
    )


def _direct_answer_prompt(lang: str) -> str:
    if lang == "zh":
        return (
            "请直接根据当前对话回答用户。"
            "不要检索数据库、文档、PubMed 或仓库代码，也不要提及检索过程。"
            "如果用户询问一般生物学概念，可以给出简明解释；如果问题需要 tModBase 中的具体记录、"
            "统计、表字段、文献或证据，请不要在直答中编造，应该由检索路由处理。"
        )
    return (
        "Answer directly from the current conversation only. "
        "Do not retrieve database, document, PubMed, or repository evidence, and do not mention retrieval. "
        "For general biology concepts, give a concise explanation. If the question needs exact tModBase records, "
        "statistics, table columns, papers, or evidence, do not invent them; the retrieval route should handle it."
    )


def _history_transform_instruction(route: ConversationRoute) -> str:
    action = route.transform_type or "rewrite"
    lang = route.target_language or "the user's requested language"
    if action == "translate":
        return f"Translate the source text into {lang}. Keep scientific names unchanged when appropriate."
    if action == "summarize":
        return "Summarize the source text concisely without adding new facts."
    return "Rewrite the source text clearly without adding new facts."


def _is_text_type(type_name: str) -> bool:
    return any(token in str(type_name).lower() for token in ["char", "text", "varchar", "longtext", "mediumtext"])


def _shorten(value: Any, limit: int = 180) -> str:
    if value is None:
        return ""
    text_value = re.sub(r"\s+", " ", str(value)).strip()
    if len(text_value) > limit:
        return text_value[: limit - 3] + "..."
    return text_value
