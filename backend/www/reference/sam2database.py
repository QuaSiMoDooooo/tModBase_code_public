import pysam
import re
import sys
import pandas as pd
import numpy as np
import os
import time
from progress.bar import IncrementalBar
from progress.counter import Counter
import getopt
import faulthandler

# 在import之后直接添加以下启用代码即可
faulthandler.enable()
# 后边正常写你的代码

args = sys.argv[:]

CIGAR_DICT = {
    "M": 0,
    "I": 1,
    "D": 2,
    "N": 3,
    "S": 4,
    "H": 5,
    "P": 6,
    "=": 7,
    "X": 8,
    "B": 9,
    "NM": 10,
}

SPECIES_PREFIX = {
    "Homo sapiens": "Homo_sapiens_",
    "Homo_sapiens": "Homo_sapiens_",
    "Mus musculus": "Mus_musculus_",
    "Mus_musculus": "Mus_musculus_",
    "Saccharomyces_cerevisiae": "Saccharomyces_cerevisiae_",
    "Saccharomyces cerevisiae": "Saccharomyces_cerevisiae_",
}


def flatten(ls):
    flat_ls = [item for sublist in ls for item in sublist]
    return flat_ls


def cigar_convert(cigar_string):
    # Convert CIGAR to LIST
    cigar_list = re.findall(r"[0-9]+[A-Z]|=", cigar_string)
    result = []
    for cigar in cigar_list:
        result.append(
            (
                CIGAR_DICT[re.search(r"[A-Z]|=", cigar).group()],
                int(re.search(r"[0-9]+", cigar).group()),
            )
        )
    return result


def mismatch_calling(cigar, seq: str, md: str, start: int):
    # 1.Completing SEQ with CIGAR

    # CIGAR requires str or list:
    # "1S15M1D3M2D1M1I13M1S"
    # [(4, 1), (0, 15), (2, 1), (0, 3), (2, 2), (0, 1), (1, 1), (0, 13), (4, 1)]
    if isinstance(cigar, str):
        cigar_list = cigar_convert(cigar)
    elif isinstance(cigar, list):
        cigar_list = cigar
    else:
        raise Exception("cigar is not a list or str")

    fragments = []
    seq_temp = seq
    symbols = []
    for index, (symbol, length) in enumerate(cigar_list):
        if symbol == 2:
            fragments.append("D" * length)
        else:
            fragments.append(seq_temp[0:length])
            seq_temp = seq_temp[length:]
        symbols.append(symbol)
    sequence_index = [index for index, symbol in enumerate(symbols) if symbol in [0, 2]]
    sequence = "".join([fragments[i] for i in sequence_index])
    seq_length = len(sequence)

    # 2.Use MD tag to find mismatch information
    md_list = re.findall("[0-9]+|\\^[ACGT]+|[ACGT]+", md)
    text_list = []
    tuple_list = []
    if list({"A", "C", "G", "T"} & set(md_list)):
        md_list.insert(0, 0)
        md_list.append(0)
        hat_index = [
            index for index, hat in enumerate(md_list) if re.match("\\^", str(hat))
        ]
        if hat_index:
            for i in hat_index:
                md_list[i - 1] = int(md_list[i - 1]) + len(md_list[i]) - 1
            hat_index.reverse()
            for i in hat_index:
                md_list.pop(i)
        base_index = [
            index for index, base in enumerate(md_list) if re.match("[ACGT]", str(base))
        ]
        for i in base_index:
            former_list = md_list[0:i]
            former_list_1 = [
                1 if re.match("[ACGT]", str(i)) else i for i in former_list
            ]
            former_list_1 = [int(x) for x in former_list_1]
            position = sum(former_list_1)
            base = sequence[position : position + 1]
            text = str(position + start) + ":" + base
            text_list.append(text)
            tuple_list.append((position + start, base))

    return {
        "fragments": fragments,
        "symbols": symbols,
        "sequence": sequence,
        "length": seq_length,
        "text": text_list,
        "tuple": tuple_list,
        "start": start,
        "end": start + seq_length,
    }


#  Test
# print(mismatch_calling(cigar="48M1I15M9S",
#                        seq="TCCTCGTTAGTATAGTGGTGAGTATCCCCGCCTGTCACGCGGGAGACCGGGGGTTCAAATCCCCCTCGCTCCG",
#                        md="19T37T5",
#                        start=1))


# {'fragments': ['TCCTCGTTAGTATAGTGGTGAGTATCCCCGCCTGTCACGCGGGAGACC', 'G', 'GGGGTTCAAATCCCC', 'CTCGCTCCG'],
# 'symbols': [0, 1, 0, 4],
# 'sequence': 'TCCTCGTTAGTATAGTGGTGAGTATCCCCGCCTGTCACGCGGGAGACCGGGGTTCAAATCCCC',
# 'length': 63,
# 'text': ['20:G', '58:A'],
# 'tuple': [(20, 'G'), (58, 'A')],
# 'start': 1,
# 'end': 64}


def read_sam(
    dataset: str,
    species: str,
    sam_path: str,
    reference_path: str,
    output_dir: str,
    q: int = 10,
):
    sam_list = []
    prefix = SPECIES_PREFIX[species]
    
    # 加载 SAM 文件
    sam_file = pysam.AlignmentFile(sam_path, mode="r")
    sam_iter = sam_file.fetch()
    print("sam File is Loading...")
    
    for i in Counter("Processed Reads: ").iter(sam_iter):
        if i.mapping_quality >= q:
            # 提取一次，避免重复调用函数
            mismatch_data = mismatch_calling(
                i.cigartuples,
                i.query_sequence,
                i.get_tag("MD"),
                i.reference_start,
            )
            sam_list.append(
                {
                    "name": i.reference_name,
                    "mismatch": mismatch_data["text"],
                    "start": mismatch_data["start"],
                    "end": mismatch_data["end"],
                }
            )
            
    df = pd.DataFrame(sam_list)
    print(f"DEBUG: 总共比对成功的 Read 数量: {len(df)}")
    
    # 读取参考 CSV
    reference_df = pd.read_csv(reference_path)
    bar = IncrementalBar("Processed tRNA: ", max=len(reference_df))
    final_df_list = []

    for _, row in reference_df.iterrows():
        name = row["name"]
        seq = row["sequence"]
        seq_ali = row["sequence_alignment"]
        bar.next()
        
        # 筛选属于当前 tRNA 的 reads
        sub_df = df[df["name"] == prefix + name].reset_index(drop=True)
        counts = len(sub_df)
        mismatch_flat_list = flatten(list(sub_df["mismatch"]))

        # 初始化统计矩阵 (150bp 长度)
        res_df = pd.DataFrame(
            columns=["cov", "A", "C", "G", "T", "total", "ref", "3end", "5end"],
            index=list(range(0, 150)),
        ).fillna(0)

        # 统计错配碱基
        for i in res_df.index:
            res_df.iloc[i, 1] = mismatch_flat_list.count(str(i) + ":A")
            res_df.iloc[i, 2] = mismatch_flat_list.count(str(i) + ":C")
            res_df.iloc[i, 3] = mismatch_flat_list.count(str(i) + ":G")
            res_df.iloc[i, 4] = mismatch_flat_list.count(str(i) + ":T")

        # 【修复点】核心：计算 Coverage 和 End 端点，必须在 tRNA 循环内部
        for j in sub_df.index:
            start_pos = int(sub_df.at[j, 'start'])
            end_pos = int(sub_df.at[j, 'end'])
            
            # 坐标防溢出处理
            safe_start = max(0, min(start_pos, 149))
            safe_end = max(0, min(end_pos, 149))
            
            res_df.iloc[safe_start:safe_end, 0] += 1  # cov
            res_df.iloc[safe_start, 7] += 1           # 5'end (原本脚本里 index 7 是 3end，依原逻辑保留)
            res_df.iloc[safe_end, 8] += 1             # 3'end (原本脚本里 index 8 是 5end，依原逻辑保留)

        res_df["total"] = res_df[["A", "C", "G", "T"]].sum(axis=1)

        # 填充参考序列
        seq_list = list(str(seq))
        res_df["ref"] = seq_list + [0] * (150 - len(seq_list))
        res_df.to_csv(f"{output_dir}/result/raw/{prefix}{name}.csv", index=True)

        # 映射到对齐后的序列 (Alignment-based stats)
        res_df_ali = pd.DataFrame(
            columns=["cov","A","C","G","T","total","ref_std","stop","mismatch","per_mismatch","3end","5end"],
            index=list(range(0, len(str(seq_ali)))),
        ).fillna(0)
        res_df_ali["ref_std"] = list(str(seq_ali))
        
        stack = 0
        for i in res_df_ali.index:
            if res_df_ali.iloc[i, 6] != "-":
                res_df_ali.iloc[i, 0:5] = res_df.iloc[stack, 0:5]
                res_df_ali.iloc[i, 10:] = res_df.iloc[stack, 7:]
                stack += 1
            
            # 错配转为字符串存入，供前端展示
            curr_vals = list(res_df_ali.iloc[i, 1:5])
            res_df_ali.iloc[i, 8] = str(curr_vals)
            denom = max(res_df_ali.iloc[i, 0], 1)
            res_df_ali.iloc[i, 9] = str([round(item / denom, 4) for item in curr_vals])

        # 计算 Stop Rate
        max_cov = res_df_ali["cov"].max()
        true_site = res_df_ali.index[res_df_ali["ref_std"] != "-"].tolist()
        if max_cov > 0:
            for i in res_df_ali.index:
                if i == 0:
                    res_df_ali.iloc[i, 7] = res_df_ali.iloc[i, 0] / max_cov
                else:
                    left_sites = [j for j in true_site if j < i]
                    prev_idx = max(left_sites) if left_sites else 0
                    diff = max(res_df_ali.iloc[i, 0] - res_df_ali.iloc[prev_idx, 0], 0)
                    res_df_ali.iloc[i, 7] = round(diff / max_cov, 4)

        # 导出结果
        res_df_ali_ng = res_df_ali.iloc[true_site]
        res_df_ali_ng.to_csv(f"{output_dir}/result/mismatch_stop_no_gap/{prefix}{name}.csv")
        res_df_ali.to_csv(f"{output_dir}/result/mismatch_stop/{prefix}{name}.csv")

        final_df_list.append({
            "dataset": dataset,
            "name": name.replace("-", "_"),
            "cov": res_df_ali["cov"].tolist(),
            "mismatch": str(res_df_ali["mismatch"].tolist()).replace("'", ""),
            "per_mismatch": str(res_df_ali["per_mismatch"].tolist()).replace("'", ""),
            "seq": seq_ali,
            "total": res_df_ali["total"].tolist(),
            "counts": counts,
            "cov_ng": res_df_ali_ng["cov"].tolist(),
            "stop_ng": res_df_ali_ng["stop"].tolist(),
            "mismatch_ng": str(res_df_ali_ng["mismatch"].tolist()).replace("'", ""),
            "per_mismatch_ng": str(res_df_ali_ng["per_mismatch_ng" if "per_mismatch_ng" in res_df_ali_ng else "per_mismatch"].tolist()).replace("'", ""),
            "raw_name": name,
            "3end": res_df_ali["3end"].tolist(),
            "5end": res_df_ali["5end"].tolist(),
        })

    # 生成最终汇总表
    if final_df_list:
        final_df = pd.DataFrame(final_df_list)
        total_all = final_df["counts"].sum()
        final_df["per_counts"] = round(final_df["counts"] / total_all, 4) if total_all > 0 else 0
        final_df.to_csv(output_dir + "/result/table.csv", index=True)
        print("\n" + str(final_df))
    else:
        print("\n⚠️ 没有发现任何匹配的 tRNA 结果，未生成汇总表。")
    
    bar.finish()



def main(argv):
    dataset = ""
    species = ""
    sam_file = ""
    reference = ""
    output_dir = ""
    try:
        opts, args = getopt.getopt(
            argv,
            "hd:s:f:r:o:",
            ["help", "dataset=", "species=", "sam_file=", "reference=", "output_dir="],
        )
    except getopt.GetoptError:
        print(
            "Error: sam2database.py -d <dataset> -s <species> -f <sam_file> -r <reference> -o <output_dir>"
        )
        sys.exit(2)
    for opt, arg in opts:
        if opt in ("-h", "--help"):
            print(
                "sam2database.py -d <dataset> -s <species> -f <sam_file> -r<reference> -o <output_dir>"
            )
            sys.exit()
        elif opt in ("-d", "--dataset"):
            dataset = arg
        elif opt in ("-s", "--species"):
            species = arg
        elif opt in ("-f", "--sam_file"):
            sam_file = arg
        elif opt in ("-r", "--reference"):
            reference = arg
        elif opt in ("-o", "--output_dir"):
            output_dir = arg

    os.system("mkdir -p " + output_dir + "/result/raw/")
    os.system("mkdir -p " + output_dir + "/result/mismatch_stop/")
    os.system("mkdir -p " + output_dir + "/result/mismatch_stop_no_gap/")

    read_sam(dataset, species, sam_file, reference, output_dir)


if __name__ == "__main__":
    main(sys.argv[1:])
