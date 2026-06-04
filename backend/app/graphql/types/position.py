
import strawberry
from typing import List, Any, Annotated, Optional, Union

from .base import BaseResponse, ErrorMessage




@strawberry.type
class PositionType:
    id: int
    position_id: Annotated[str, strawberry.field(name="position_id")]
    text: str

    @classmethod
    def from_model(cls, data: Any) -> "PositionType":
        return cls(
            id=getattr(data, "id"),
            position_id=getattr(data, "position_id", ""),
            text=getattr(data, "text", "")
        )

@strawberry.type
class PositionList(BaseResponse):
    items: List[PositionType]
    total_count: int
    has_more: bool

PositionResult = Annotated[
    Union[PositionList, ErrorMessage], 
    strawberry.union("PositionResult")
]