import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage





# TS 
@strawberry.type
class TSType:
    id: int
    tRF: Annotated[Optional[str], strawberry.field(name="tRF")] = ""
    tRNA: Annotated[Optional[str], strawberry.field(name="tRNA")] = ""
    type: Optional[str] = ""
    seq: Optional[str] = ""
    tsRNAid: Annotated[Optional[str], strawberry.field(name="tsRNAid")] = ""
    startend: Optional[str] = ""
    start: Optional[str] = ""
    end: Optional[str] = ""
    name: Optional[str] = ""
    mod: Optional[str] = ""
    position: Optional[str] = ""

    @classmethod
    def from_model(cls, data: Any) -> "TSType":
        def get_v(key: str, default: str = ""):
            val = data.get(key) if isinstance(data, dict) else getattr(data, key, None)
            return str(val) if val is not None else default
        return cls(
            id=int(get_v("id", "0")),
            tRF=get_v("tRF"),
            tRNA=get_v("tRNA"),
            type=get_v("type"),
            seq=get_v("seq"),
            tsRNAid=get_v("tsRNAid"),
            startend=get_v("startend"),
            start=get_v("start"),
            end=get_v("end"),
            name=get_v("name"),
            mod=get_v("mod"),
            position=get_v("position")
        )

@strawberry.type
class TSList(BaseResponse):
    items: List[TSType]
    total_count: int
    has_more: bool

TSResponse = Annotated[
    Union[TSList, ErrorMessage],
    strawberry.union("TSResponse")
]