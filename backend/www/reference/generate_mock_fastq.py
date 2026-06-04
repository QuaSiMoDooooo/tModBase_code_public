import random


def generate_mock_fastq():
    # 模拟一条来自 tRNA-Ala-AGC-1 的 Read
    # 原始: GGGCGTGTGGCGTAGTCGGTAGCGCGCTCCCTTAGCATGGGAGAGGTCTCCGGTTCGATTCCGGACTCGTCCA
    # 模拟在第 20 位发生错配 (G -> A)
    ref_seq = (
        "GGGCGTGTGGCGTAGTCGGTAGCGCGCTCCCTTAGCATGGGAGAGGTCTCCGGTTCGATTCCGGACTCGTCCA"
    )
    mock_read = ref_seq[:19] + "A" + ref_seq[20:]

    with open("mock_reads.fastq", "w") as f:
        for i in range(100):  # 生成100条相同的Read用来测试覆盖度
            f.write(f"@Read_{i}\n")
            f.write(f"{mock_read}\n")
            f.write(f"+\n")
            f.write(f"{'I' * len(mock_read)}\n")  # 'I' 代表高质量得分


if __name__ == "__main__":
    generate_mock_fastq()
