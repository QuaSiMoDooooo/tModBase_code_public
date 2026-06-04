from sqlalchemy import inspect
import strawberry
from typing import List, Any, Annotated, Optional, Union

from app.core.response import UnifiedResponse
from .base import BaseResponse, ErrorMessage




@strawberry.type
class PseudoPeakType:
    peak: List[float]
    ws: int
    ratio: float

@strawberry.type
class PseudoPeakList(BaseResponse):
    items: PseudoPeakType
    total_count: int = 1


# 重点：为 REST 定义一个 Pydantic 版的包装类（如果还没定义）
class PseudoPeakRestResponse(UnifiedResponse):
    # 强制声明 data 的类型是刚才定义的 List 类
    data: Optional[PseudoPeakList] = None

PseudoPeakResponse = Annotated[
    Union[PseudoPeakList, ErrorMessage], 
    strawberry.union("PseudoPeakResponse")
]