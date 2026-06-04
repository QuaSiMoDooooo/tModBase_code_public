

import strawberry
from typing import List, Any, Annotated, Optional, Union

from app.models.enzyme import Enzyme
from app.models.modification_enzyme import ModificationEnzyme
from .base import BaseResponse, ErrorMessage


# 3表查询 enzyme + modification_enzyme + modification_entry
#     sql="SELECT * FROM enzyme INNER JOIN modification_enzyme ON modification_enzyme.enzyme_name=enzyme.enz_name INNER JOIN modification_entry On modification_entry.mod_name='%s' and modification_enzyme.modification_name=modification_entry.mod_name" % name
@strawberry.type
class RelatedEnzymeType:
    # 来自 enzyme 表
    id: int
    uniprot: Optional[str] = ""
    enz_name: Annotated[Optional[str], strawberry.field(name="enz_name")] = ""
    full_name: Annotated[Optional[str], strawberry.field(name="full_name")] = ""
    category: Optional[str] = ""
    type: Optional[str] = ""
    
    # 来自 modification_enzyme 表
    modification_name: Annotated[Optional[str], strawberry.field(name="modification_name")] = ""
    substrate: Optional[str] = ""
    position: Optional[str] = ""

    @classmethod
    def from_joined_model(cls, enzyme: Enzyme, mod_enz: ModificationEnzyme) -> "RelatedEnzymeType":
        """从两个模型对象中提取字段"""
        return cls(
            id=enzyme.id,
            uniprot=enzyme.uniprot,
            enz_name=enzyme.enz_name,
            full_name=enzyme.full_name,
            category=enzyme.category,
            type=enzyme.type,
            modification_name=mod_enz.modification_name,
            substrate=mod_enz.substrate,
            position=mod_enz.position
        )

@strawberry.type
class RelatedEnzymeList(BaseResponse):
    items: List[RelatedEnzymeType]
    total_count: int

RelatedEnzymeResult = Annotated[
    Union[RelatedEnzymeList, ErrorMessage], 
    strawberry.union("RelatedEnzymeResult")
]