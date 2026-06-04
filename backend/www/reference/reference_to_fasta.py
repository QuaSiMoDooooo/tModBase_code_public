import pandas as pd
import re

csv_file = "Saccharomyces_cerevisiae_reference.csv"
output_fasta = "tRNA_refs.fasta"
prefix = "Saccharomyces_cerevisiae_"


def generate_fasta_safe():
    # 1. 加载数据，丢弃包含空名字或空序列的行
    df = pd.read_csv(csv_file).dropna(subset=["name", "sequence"])

    with open(output_fasta, "w") as f:
        for _, row in df.iterrows():
            # 2. 清理 ID：去除空格，并确保没有 Bowtie2 讨厌的特殊字符
            raw_name = str(row["name"]).strip()
            clean_name = re.sub(
                r"[^\w\-\.]", "_", raw_name
            )  # 只允许字母数字下划线横杠点
            fasta_id = f"{prefix}{clean_name}"

            # 3. 清理序列：强制大写，去除空格/换行，确保只有 ATCGUN
            # 有些 tRNA 数据库包含小写或特殊修饰符，比对前需清理
            raw_seq = str(row["sequence"]).strip().upper()
            clean_seq = re.sub(r"[^ATCGUN]", "", raw_seq)

            if len(clean_seq) > 0:
                f.write(f">{fasta_id}\n")
                f.write(f"{clean_seq}\n")

    print(f"✅ 已生成清理后的 FASTA: {output_fasta} (共 {len(df)} 条)")


if __name__ == "__main__":
    generate_fasta_safe()
