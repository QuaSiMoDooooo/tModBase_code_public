
import strawberry
from typing import List, Any, Annotated, Optional, Union

from app.graphql.types.tissue import TrnaEntryItem
from .base import BaseResponse, ErrorMessage



@strawberry.type
class TrnaEntryList(BaseResponse):
    items: List[TrnaEntryItem]
    total_count: int

# --- 2. 定义最终响应 Union ---
TrnaEntryResponse = Annotated[
    Union[TrnaEntryList, ErrorMessage], 
    strawberry.union("TrnaEntryResponse")
]