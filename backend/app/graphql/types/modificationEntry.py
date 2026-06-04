import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage



# select modification_entry 接口
@strawberry.type
class ModificationEntryType:
    mod_id: int
    mod_name: Optional[str] = ""
    mod_full_name: Optional[str] = ""
    mod_category: Optional[str] = ""
    mod_PubChem: Optional[str] = ""
    mod_related_enzyme_human: Optional[str] = ""
    mod_reference: Optional[str] = ""
    mod_site: Optional[str] = ""

    @classmethod
    def from_model(cls, data: Any) -> "ModificationEntryType":
        def get_v(key: str, default: str = ""):
            val = data.get(key) if isinstance(data, dict) else getattr(data, key, None)
            return str(val) if val is not None else default
        return cls(
            mod_id=int(get_v("mod_id", "0")),
            mod_name=get_v("mod_name"),
            mod_full_name=get_v("mod_full_name"),
            mod_category=get_v("mod_category"),
            mod_PubChem=get_v("mod_PubChem"),
            mod_related_enzyme_human=get_v("mod_related_enzyme_human"),
            mod_reference=get_v("mod_reference"),
            mod_site=get_v("mod_site")
        )

@strawberry.type
class ModificationList(BaseResponse):
    items: List[ModificationEntryType]
    total_count: int

# 定义 Union 类型
ModificationResponse = Annotated[
    Union[ModificationList, ErrorMessage],
    strawberry.union("ModificationResponse")
]