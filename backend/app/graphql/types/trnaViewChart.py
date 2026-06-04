
import strawberry
from typing import List, Any, Annotated, Optional, Union

from app.graphql.types.entity import EntityType
from .base import BaseResponse, ErrorMessage

# get-trna-view-chart/name/dataset
# --- 1. 定义专属返回包装类 ---
@strawberry.type
class TrnaViewChartList(BaseResponse):
    items: List[EntityType]  # 复用已有的 EntityType
    total_count: int

# --- 2. 定义专属 Union 结果 ---
TrnaViewChartResult = Annotated[
    Union[TrnaViewChartList, ErrorMessage], 
    strawberry.union("TrnaViewChartResult")
]
