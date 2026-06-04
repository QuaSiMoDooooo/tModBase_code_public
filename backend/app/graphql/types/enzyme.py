import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage



@strawberry.type
class EnzymeType:
    id: int
    uniprot: Optional[str] = ""
    enz_name: Annotated[Optional[str], strawberry.field(name="enz_name")] = ""
    full_name: Annotated[Optional[str], strawberry.field(name="full_name")] = ""
    category: Optional[str] = ""
    type: Optional[str] = ""

    @classmethod
    def from_model(cls, data: Any) -> "EnzymeType":
        def get_v(key: str, default: str = ""):
            val = data.get(key) if isinstance(data, dict) else getattr(data, key, None)
            return str(val) if val is not None else default
        return cls(
            id=int(get_v("id", "0")),
            uniprot=get_v("uniprot"),
            enz_name=get_v("enz_name"),
            full_name=get_v("full_name"),
            category=get_v("category"),
            type=get_v("type")
        )

@strawberry.type
class EnzymeList(BaseResponse):
    items: List[EnzymeType]
    total_count: int

# 定义 Union 类型用于错误处理
EnzymeResponse = Annotated[
    Union[EnzymeList, ErrorMessage],
    strawberry.union("EnzymeResponse")
]