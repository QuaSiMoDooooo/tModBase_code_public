
import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage


@strawberry.type
class LCMSType:
    index: int
    id_str: Annotated[Optional[str], strawberry.field(name="ID")] = ""
    species: Optional[str] = ""
    # 处理斜杠和空格映射
    condition_stress: Annotated[Optional[str], strawberry.field(name="condition_stress")] = ""
    strain_cell_line: Annotated[Optional[str], strawberry.field(name="strain_cell_line")] = ""
    method: Optional[str] = ""
    pmid: Optional[str] = ""
    change_trna_modification: Annotated[Optional[str], strawberry.field(name="change_trna_modification")] = ""
    change_protein: Annotated[Optional[str], strawberry.field(name="change_protein")] = ""

    @classmethod
    def from_model(cls, data: Any) -> "LCMSType":
        def get_v(key: str, default: str = ""):
            val = getattr(data, key, None)
            return str(val) if val is not None else default
        
        return cls(
            index=int(get_v("index", "0")),
            id_str=get_v("id_str"),
            species=get_v("species"),
            condition_stress=get_v("condition_stress"),
            strain_cell_line=get_v("strain_cell_line"),
            method=get_v("method"),
            pmid=get_v("pmid"),
            change_trna_modification=get_v("change_trna_modification"),
            change_protein=get_v("change_protein")
        )

@strawberry.type
class LCMSList(BaseResponse):
    items: List[LCMSType]
    total_count: int
    has_more: bool

LCMSResponse = Annotated[
    Union[LCMSList, ErrorMessage],
    strawberry.union("LCMSResponse")
]