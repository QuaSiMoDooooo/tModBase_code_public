from sqlalchemy import inspect
import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage



# rmp-de
@strawberry.type
class RmpDEType:
    id: int
    name: Optional[str] = ""
    logFC: Optional[float] = 0.0
    pvalue: Optional[float] = 0.0
    adj_pvalue: Optional[float] = 0.0
    project: Optional[str] = ""

    @classmethod
    def from_model(cls, data: Any) -> Optional["RmpDEType"]:
        if data is None: return None
        instance = cls(id=getattr(data, "id", 0))
        # 使用 inspect 动态填充以处理可能存在的 longtext 字段
        mapper = inspect(data.__class__)
        for attr in mapper.column_attrs:
            key = attr.key
            if hasattr(instance, key):
                val = getattr(data, key, None)
                setattr(instance, key, val if val is not None else (0.0 if isinstance(val, float) else ""))
        return instance

@strawberry.type
class RmpDEList(BaseResponse):
    items: List[RmpDEType]
    total_count: int

RmpDEResponse = Annotated[
    Union[RmpDEList, ErrorMessage],
    strawberry.union("RmpDEResponse")
]
