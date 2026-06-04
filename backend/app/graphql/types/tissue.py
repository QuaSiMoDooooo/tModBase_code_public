
import strawberry
from typing import List, Any, Annotated, Optional, Union

from app.graphql.types.hg38 import HG38Type
from app.graphql.types.mm39 import MM39Type
from app.graphql.types.sce import SCEType
from .base import BaseResponse, ErrorMessage


# tissue
@strawberry.type
class TissuePoint:
    dataset_info: str # 对应原 {"dataset": "..."} 的 JSON 字符串
    pos_index: int
    value: float

@strawberry.type
class TissueResultList(BaseResponse):
    items: List[TissuePoint]
    total_count: int

TissueResponse = Annotated[
    Union[TissueResultList, ErrorMessage],
    strawberry.union("TissueResponse")
]


# get_trna_entry/species/name
# --- 1. 定义返回成员的 Union (包含之前定义的类型) ---
TrnaEntryItem = Annotated[
    Union[HG38Type, MM39Type, SCEType], 
    strawberry.union("TrnaEntryItem")
]