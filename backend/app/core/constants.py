from typing import Optional
import logging

BASE_TO_INDEX = {"A": 0, "C": 1, "G": 2, "T": 3}

SPECIES_CONVERT={
    'HSA':'Homo sapiens',
    'MMU':'Mus musculus',
    'SCE':'Saccharomyces cerevisiae',
    'MTU':'Mycobacterium',
    'ECO':'Escherichia coli',
    'ATH':'Arabidopsis thaliana',
    'DME':'Drosophila melanogaster',
    'Homo sapiens':'HSA',
    'Mus musculus':'MMU',
    'Saccharomyces cerevisiae':'SCE',
    'Mycobacterium':'MTU',
    'Escherichia coli':'ECO',
    'Arabidopsis thaliana':'ATH',
    'Drosophila melanogaster':'DME'
}

# 自动生成反向字典，避免手动维护两份
REVERSE_SPECIES_MAP = {v: k for k, v in SPECIES_CONVERT.items()}


def get_species_by_dataset(dataset: str) -> Optional[str]:
    try:
        parts = dataset.split('_')
        if len(parts) < 2:
            return None
        
        abb = parts[1].upper()
        species = SPECIES_CONVERT.get(abb)
        
        # --- 埋点预留 ---
        if not species:
            # 记录：用户尝试查询了一个系统未记录的物种缩写
            # 这对后期分析“用户到底在查什么”非常重要
            logging.warning(f"Unknown species abbreviation detected: {abb} from dataset: {dataset}")
            
        return species
    except Exception:
        return None