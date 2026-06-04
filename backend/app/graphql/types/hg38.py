

import strawberry
from typing import List, Any, Annotated, Optional, Union

from .base import BaseResponse, ErrorMessage

@strawberry.type
class HG38Type:
    id: int
    name: Optional[str] = ""
    sequence: Optional[str] = ""
    ID_db: Annotated[Optional[str], strawberry.field(name="ID_db")] = ""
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
    def from_model(cls, data: Any) -> "HG38Type":
        def get_v(key: str, default: str = ""):
            val = data.get(key) if isinstance(data, dict) else getattr(data, key, None)
            return str(val) if val is not None else default
        return cls(
            id=int(get_v("id", "0")),
            name=get_v("name"),
            sequence=get_v("sequence"),
            ID_db=get_v("ID_db"),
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
class HG38List(BaseResponse):
    items: List[HG38Type]
    total_count: int
    has_more: bool

HG38Result = Annotated[
    Union[HG38List, ErrorMessage],
    strawberry.union("HG38Result")
]