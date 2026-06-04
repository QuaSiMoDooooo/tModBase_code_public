import strawberry
from typing import List, Any, Annotated, Union, Optional
from .base import BaseResponse, ErrorMessage

@strawberry.type
class DatasetSummaryItem:
    id: int
    gse: str = ""
    gsm: str = ""
    library_construction: str = ""
    technology: str = ""
    species: str = ""
    sample: str = ""
    treatment: str = ""
    dataset: str = ""
    technology_class: str = ""
    rt_enzyme: str = ""
    srr: str = ""

    @classmethod
    def from_model(cls, model: Any) -> "DatasetSummaryItem":
        # 💡 從 SQLAlchemy 模型轉換為 GraphQL 類型
        return cls(
            id=getattr(model, "id", 0),
            gse=getattr(model, "gse", ""),
            gsm=getattr(model, "gsm", ""),
            library_construction=getattr(model, "library_construction", ""),
            technology=getattr(model, "technology", ""),
            species=getattr(model, "species", ""),
            sample=getattr(model, "sample", ""),
            treatment=getattr(model, "treatment", ""),
            dataset=getattr(model, "dataset", ""),
            technology_class=getattr(model, "technology_class", ""),
            rt_enzyme=getattr(model, "rt_enzyme", ""),
            srr=getattr(model, "srr", "")
        )

@strawberry.type
class DatasetSummaryList(BaseResponse):
    items: List[DatasetSummaryItem] # 💡 這裡改為專屬的 Item 類型
    total_count: int
    trace_id: str = "N/A"

DatasetSummaryResult = Annotated[
    Union[DatasetSummaryList, ErrorMessage], 
    strawberry.union("DatasetSummaryResult")
]
