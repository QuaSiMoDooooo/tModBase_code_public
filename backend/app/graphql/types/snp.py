

import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage


# snp
@strawberry.type
class SNPType:
    f1: str
    V1: Annotated[Optional[str], strawberry.field(name="V1")] = ""
    parent: Optional[str] = ""
    child: Optional[str] = ""
    modification: Optional[str] = ""
    chr: Optional[str] = ""
    position: Optional[str] = ""
    rs: Optional[str] = ""
    type: Optional[str] = ""
    Allele: Annotated[Optional[str], strawberry.field(name="Allele")] = ""
    chrpos: Optional[str] = ""

    @classmethod
    def from_model(cls, data: Any) -> "SNPType":
        def get_v(key: str, default: str = ""):
            val = getattr(data, key, None)
            return str(val) if val is not None else default
        
        return cls(
            f1=get_v("f1"),
            V1=get_v("V1"),
            parent=get_v("parent"),
            child=get_v("child"),
            modification=get_v("modification"),
            chr=get_v("chr"),
            position=get_v("position"),
            rs=get_v("rs"),
            type=get_v("type"),
            Allele=get_v("Allele"),
            chrpos=get_v("chrpos")
        )

@strawberry.type
class SNPList(BaseResponse):
    items: List[SNPType]
    total_count: int
    has_more: bool

SNPResponse = Annotated[
    Union[SNPList, ErrorMessage],
    strawberry.union("SNPResponse")
]
