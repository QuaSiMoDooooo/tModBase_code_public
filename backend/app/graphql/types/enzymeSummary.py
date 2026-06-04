
import strawberry
from typing import List, Any, Annotated, Optional, Union

from app.graphql.types.enzyme import EnzymeType
from .base import BaseResponse, ErrorMessage


# enzyme summary
@strawberry.type
class EnzymeSummaryList(BaseResponse):
    items: List[EnzymeType] # 复用已有的 EnzymeType
    total_count: int

# --- 2. 定义专属 Union 结果 ---
EnzymeSummaryResult = Annotated[
    Union[EnzymeSummaryList, ErrorMessage], 
    strawberry.union("EnzymeSummaryResult")
]