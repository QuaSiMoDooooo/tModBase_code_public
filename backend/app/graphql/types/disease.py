import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage



# disease

@strawberry.type
class DiseaseType:
    id: int
    category: Optional[str] = ""
    # 映射 Disease 到 disease_name，避免与类名或保留字冲突
    disease: Annotated[Optional[str], strawberry.field(name="disease")] = ""
    gene: Optional[str] = ""
    
    # 特殊列名映射：统一使用下划线风格
    rna_modification: Annotated[Optional[str], strawberry.field(name="rna_modification")] = ""
    trna_species: Annotated[Optional[str], strawberry.field(name="trna_species")] = ""
    modification_enzyme: Annotated[Optional[str], strawberry.field(name="modification_enzyme")] = ""
    
    mechanism: Optional[str] = ""
    pmid: Optional[str] = ""
    comments: Optional[str] = ""
    source: Optional[str] = ""

    @classmethod
    def from_model(cls, data: Any) -> "DiseaseType":
        def get_v(key: str, default: str = ""):
            val = getattr(data, key, None)
            return str(val) if val is not None else default
        
        return cls(
            id=int(get_v("id", "0")),
            category=get_v("category"),
            disease=get_v("disease_name"), # 对应 Model 里的 disease_name
            gene=get_v("gene"),
            rna_modification=get_v("rna_modification"),
            trna_species=get_v("trna_species"),
            modification_enzyme=get_v("modification_enzyme_info"), # 对应 Model 别名
            mechanism=get_v("mechanism"),
            pmid=get_v("pmid"),
            comments=get_v("comments"),
            source=get_v("source")
        )

@strawberry.type
class DiseaseList(BaseResponse):
    items: List[DiseaseType]
    total_count: int
    has_more: bool

DiseaseResponse = Annotated[
    Union[DiseaseList, ErrorMessage],
    strawberry.union("DiseaseResponse")
]