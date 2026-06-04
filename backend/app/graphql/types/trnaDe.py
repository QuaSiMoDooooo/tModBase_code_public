from sqlalchemy import inspect
import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage



# trna-de
@strawberry.type
class TrnaDEType:
    id: int
    name: Optional[str] = ""
    logFC: Optional[float] = 0.0
    pvalue: Optional[float] = 0.0
    adj_pvalue: Optional[float] = 0.0
    project: Optional[str] = ""

    @classmethod
    def from_model(cls, data: Any) -> Optional["TrnaDEType"]:
        if data is None: return None
        instance = cls(id=getattr(data, "id", 0))
        mapper = inspect(data.__class__)
        for attr in mapper.column_attrs:
            key = attr.key
            if hasattr(instance, key):
                val = getattr(data, key, None)
                # 处理 float 可能为 None 的情况
                setattr(instance, key, val if val is not None else 0.0)
        return instance

@strawberry.type
class TrnaDEList(BaseResponse):
    items: List[TrnaDEType]
    total_count: int

TrnaDEResponse = Annotated[
    Union[TrnaDEList, ErrorMessage],
    strawberry.union("TrnaDEResponse")
]