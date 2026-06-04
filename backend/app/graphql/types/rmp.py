from sqlalchemy import inspect
import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage


# rmp
@strawberry.type
class RMPType:
    index: int
    project: Optional[str] = ""
    id: Optional[str] = ""
    symbol: Optional[str] = ""
    tumor: Optional[str] = ""
    tumor_sample: Annotated[Optional[str], strawberry.field(name="tumor_sample")] = ""
    normal: Optional[str] = ""
    normal_sample: Annotated[Optional[str], strawberry.field(name="normal_sample")] = ""

    @classmethod
    def from_model(cls, data: Any) -> Optional["RMPType"]:
        if data is None:
            return None
        
        # 实例化
        instance = cls(index=getattr(data, "index", 0))
        
        # 使用 inspect 确保 Python 属性名对齐
        mapper = inspect(data.__class__)
        for attr in mapper.column_attrs:
            key = attr.key
            if hasattr(instance, key):
                val = getattr(data, key, "")
                setattr(instance, key, str(val) if val is not None else "")
                
        return instance

@strawberry.type
class RMPList(BaseResponse):
    items: List[RMPType]
    total_count: int

RMPResult = Annotated[
    Union[RMPList, ErrorMessage], 
    strawberry.union("RMPResult")
]