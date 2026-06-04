
import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage


# '/get-heatmap/<dataset>/<base>/<gap>/rowname'
@strawberry.type
class HeatmapRowList(BaseResponse):
    items: List[str]
    total_count: int

HeatmapRowResponse = Annotated[
    Union[HeatmapRowList, ErrorMessage],
    strawberry.union("HeatmapRowResponse")
]