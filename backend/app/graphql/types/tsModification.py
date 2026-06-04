import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage





# ts_modification
@strawberry.type
class TsModificationType:
    id: int
    tRNA: Optional[str] = ""
    # 显式指定 GraphQL 中的字段名，与数据库逻辑解耦，同时对齐前端习惯
    modification_enzyme: Annotated[Optional[str], strawberry.field(name="modification_enzyme")] = ""
    modification_site: Annotated[Optional[str], strawberry.field(name="modification_site")] = ""
    modification_type: Annotated[Optional[str], strawberry.field(name="modification_type")] = ""
    species: Optional[str] = ""
    mechanism: Optional[str] = ""
    references: Optional[str] = ""

    @classmethod
    def from_model(cls, data: Any) -> "TsModificationType":
        def get_v(key: str, default: str = ""):
            # 兼容处理：支持 SQLAlchemy 对象属性访问
            val = getattr(data, key, None)
            return str(val) if val is not None else default
        
        return cls(
            id=int(get_v("id", "0")),
            tRNA=get_v("tRNA"),
            modification_enzyme=get_v("modification_enzyme"),
            modification_site=get_v("modification_site"),
            modification_type=get_v("modification_type"),
            species=get_v("species"),
            mechanism=get_v("mechanism"),
            references=get_v("references")
        )

@strawberry.type
class TsModificationList(BaseResponse):
    items: List[TsModificationType]
    total_count: int
    has_more: bool

TsModificationResponse = Annotated[
    Union[TsModificationList, ErrorMessage],
    strawberry.union("TsModificationResponse")
]