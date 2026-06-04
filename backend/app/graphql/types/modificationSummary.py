
import strawberry
from typing import List, Any, Annotated, Optional, Union

from app.graphql.types.modificationEntry import ModificationEntryType
from .base import BaseResponse, ErrorMessage



# --- 1. 定义专属返回包装类 ---
@strawberry.type
class ModificationSummaryList(BaseResponse):
    items: List[ModificationEntryType]
    total_count: int

# --- 2. 定义专属 Union 结果 ---
ModificationSummaryResult = Annotated[
    Union[ModificationSummaryList, ErrorMessage], 
    strawberry.union("ModificationSummaryResult")
]