import strawberry
from typing import List, Any, Annotated, Optional, Union

from .base import BaseResponse, ErrorMessage



# sce 酵母
@strawberry.type
class SCEType:
    id: int
    raw_name: Annotated[Optional[str], strawberry.field(name="raw_name")] = ""
    db_name: Annotated[Optional[str], strawberry.field(name="db_name")] = ""
    sequence_db: Annotated[Optional[str], strawberry.field(name="sequence_db")] = ""
    structure: Optional[str] = ""
    sequence_alignment: Annotated[Optional[str], strawberry.field(name="sequence_alignment")] = ""
    AA: Optional[str] = ""
    anticodon: Optional[str] = ""
    type: Optional[str] = ""
    variants: Optional[str] = ""
    name: Optional[str] = ""
    species: Optional[str] = ""

    @classmethod
    def from_model(cls, data: Any) -> "SCEType":
        def get_v(key: str, default: str = ""):
            val = data.get(key) if isinstance(data, dict) else getattr(data, key, None)
            return str(val) if val is not None else default
        return cls(
            id=int(get_v("id", "0")),
            raw_name=get_v("raw_name"),
            db_name=get_v("db_name"),
            sequence_db=get_v("sequence_db"),
            structure=get_v("structure"),
            sequence_alignment=get_v("sequence_alignment"),
            AA=get_v("AA"),
            anticodon=get_v("anticodon"),
            type=get_v("type"),
            variants=get_v("variants"),
            name=get_v("name"),
            species=get_v("species")
        )

@strawberry.type
class SCEList(BaseResponse):
    items: List[SCEType]
    total_count: int
    has_more: bool

SCEResponse = Annotated[
    Union[SCEList, ErrorMessage],
    strawberry.union("SCEResponse")
]