import strawberry
from typing import List, Any, Annotated, Union
from .base import BaseResponse, ErrorMessage


@strawberry.type 
class DatasetEntryType:
    id: int
    gse: str = ""
    gsm: str = ""
    technology: str = ""
    species: str = ""
    sample: str = ""
    treatment: str = ""
    dataset: str = ""
    under_construction: int = 0
    srr: str = ""

    @classmethod
    def from_model(cls, data: Any) -> "DatasetEntryType":
        """同理兼容字典和对象"""
        def get_v(key: str, default: Any = ""):
            val = data.get(key) if isinstance(data, dict) else getattr(data, key, None)
            return val if val is not None else default

        return cls(
            id=get_v("id", 0),
            gse=get_v("gse"),
            gsm=get_v("gsm"),
            technology=get_v("technology"),
            species=get_v("species"),
            sample=get_v("sample"),
            treatment=get_v("treatment"),
            dataset=get_v("dataset"),
            under_construction=get_v("under_construction", 0),
            srr=get_v("srr")
        )
   

@strawberry.type
class DatasetEntryList(BaseResponse): # 👈 继承基类
    items: List[DatasetEntryType]
    total_count: int


AllDatasetEntriesResult = Annotated[
    Union[DatasetEntryList, ErrorMessage],
    strawberry.union("AllDatasetEntriesResult")
]