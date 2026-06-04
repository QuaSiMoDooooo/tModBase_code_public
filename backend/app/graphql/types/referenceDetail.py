from strawberry.scalars import JSON
import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage





# get-mm39/name, get-hg38/name, get-sce-ref/name
# --- 1. 定义包装类型 ---
@strawberry.type
class ReferenceDetailList(BaseResponse):
    # 必须使用 JSON，因为 GraphQL 需要一个具体的标量类型来处理字典
    items: List[JSON] 
    total_count: int

ReferenceDetailResponse = Annotated[
    Union[ReferenceDetailList, ErrorMessage],
    strawberry.union("ReferenceDetailResponse")
]