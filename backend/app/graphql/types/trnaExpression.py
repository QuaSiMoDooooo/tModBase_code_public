import strawberry
from typing import List, Any, Annotated, Optional, Union

from .base import BaseResponse, ErrorMessage



@strawberry.type
class TrnaExpressionType:
    f1: int
    project: Optional[str] = ""
    name: Optional[str] = ""
    tumor: Optional[str] = ""
    tumor_sample: Annotated[Optional[str], strawberry.field(name="tumor_sample")] = ""
    normal: Optional[str] = ""
    normal_sample: Annotated[Optional[str], strawberry.field(name="normal_sample")] = ""

    @classmethod
    def from_model(cls, data: Any) -> "TrnaExpressionType":
        def get_v(key: str, default: str = ""):
            val = data.get(key) if isinstance(data, dict) else getattr(data, key, None)
            return str(val) if val is not None else default
        return cls(
            f1=int(get_v("f1", "0")),
            project=get_v("project"),
            name=get_v("name"),
            tumor=get_v("tumor"),
            tumor_sample=get_v("tumor_sample"),
            normal=get_v("normal"),
            normal_sample=get_v("normal_sample")
        )

@strawberry.type
class TrnaExpressionList(BaseResponse):
    items: List[TrnaExpressionType]
    total_count: int
    has_more: bool

TrnaExpressionResult = Annotated[
    Union[TrnaExpressionList, ErrorMessage], 
    strawberry.union("TrnaExpressionResult")
]