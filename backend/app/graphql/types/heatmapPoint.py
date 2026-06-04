
import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage

# '/get-heatmap/<dataset>/<base>/<gap>'
@strawberry.type
class HeatmapPoint:
    pos_index: int
    name: str
    value: float

@strawberry.type
class HeatmapDataList(BaseResponse):
    items: List[HeatmapPoint]
    total_count: int

HeatmapDataResponse = Annotated[
    Union[HeatmapDataList, ErrorMessage],
    strawberry.union("HeatmapDataResponse")
]
