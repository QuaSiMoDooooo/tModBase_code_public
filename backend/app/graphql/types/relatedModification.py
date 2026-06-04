

import strawberry
from typing import List, Any, Annotated, Optional, Union

from app.models.modification_entry import ModificationEntry
from app.models.modification_enzyme import ModificationEnzyme
from .base import BaseResponse, ErrorMessage


# 3表联合查询     sql="SELECT * FROM modification_entry INNER JOIN modification_enzyme ON modification_enzyme.modification_name=modification_entry.mod_name INNER JOIN enzyme On enzyme.enz_name='%s' and modification_enzyme.enzyme_name=enzyme.enz_name" % name

@strawberry.type
class RelatedModificationType:
    # 来自 modification_entry 表的字段
    mod_id: int
    mod_name: Annotated[Optional[str], strawberry.field(name="mod_name")] = ""
    mod_full_name: Annotated[Optional[str], strawberry.field(name="mod_full_name")] = ""
    mod_category: Optional[str] = ""
    mod_PubChem: Optional[str] = ""
    mod_site: Optional[str] = ""
    
    # 来自 modification_enzyme 表的关联字段
    enzyme_name: Annotated[Optional[str], strawberry.field(name="enzyme_name")] = ""
    substrate: Optional[str] = ""
    position: Optional[str] = ""

    @classmethod
    def from_joined_model(cls, mod: ModificationEntry, mod_enz: ModificationEnzyme) -> "RelatedModificationType":
        """工厂方法：从 JOIN 查询结果的两个模型对象中提取并合并字段"""
        def get_v(obj, key, default=""):
            val = getattr(obj, key, None)
            return str(val) if val is not None else default

        return cls(
            mod_id=mod.mod_id,
            mod_name=get_v(mod, "mod_name"),
            mod_full_name=get_v(mod, "mod_full_name"),
            mod_category=get_v(mod, "mod_category"),
            mod_PubChem=get_v(mod, "mod_PubChem"),
            mod_site=get_v(mod, "mod_site"),
            enzyme_name=get_v(mod_enz, "enzyme_name"),
            substrate=get_v(mod_enz, "substrate"),
            position=get_v(mod_enz, "position")
        )

# --- 2. 定义包装类与 Union 结果 ---
@strawberry.type
class RelatedModificationList(BaseResponse):
    items: List[RelatedModificationType]
    total_count: int
    has_more: bool = False

RelatedModificationResult = Annotated[
    Union[RelatedModificationList, ErrorMessage], 
    strawberry.union("RelatedModificationResult")
]
