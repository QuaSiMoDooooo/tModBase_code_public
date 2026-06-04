import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage





# mm39
@strawberry.type
class MM39Type:
    id: int
    name: Optional[str] = ""
    sequence: Optional[str] = ""
    sequence_db: Annotated[Optional[str], strawberry.field(name="sequence_db")] = ""
    structure: Optional[str] = ""
    sequence_alignment: Annotated[Optional[str], strawberry.field(name="sequence_alignment")] = ""
    comment: Optional[str] = ""
    raw_name: Annotated[Optional[str], strawberry.field(name="raw_name")] = ""
    species: Optional[str] = ""
    AA: Optional[str] = ""
    anticodon: Optional[str] = ""
    type: Optional[str] = ""
    variants: Optional[str] = ""

    @classmethod
    def from_model(cls, data: Any) -> "MM39Type":
        def get_v(key: str, default: str = ""):
            val = data.get(key) if isinstance(data, dict) else getattr(data, key, None)
            return str(val) if val is not None else default
        return cls(
            id=int(get_v("id", "0")),
            name=get_v("name"),
            sequence=get_v("sequence"),
            sequence_db=get_v("sequence_db"),
            structure=get_v("structure"),
            sequence_alignment=get_v("sequence_alignment"),
            comment=get_v("comment"),
            raw_name=get_v("raw_name"),
            species=get_v("species"),
            AA=get_v("AA"),
            anticodon=get_v("anticodon"),
            type=get_v("type"),
            variants=get_v("variants")
        )

@strawberry.type
class MM39List(BaseResponse):
    items: List[MM39Type]
    total_count: int
    has_more: bool

MM39Response = Annotated[
    Union[MM39List, ErrorMessage],
    strawberry.union("MM39Response")
]