
import strawberry
from typing import List, Any, Annotated, Optional, Union

from app.graphql.types.modomics import ModomicsType
from .base import BaseResponse, ErrorMessage

@strawberry.type
class ModomicsSpeciesList(BaseResponse):
    items: List[ModomicsType]
    total_count: int 
    has_more: bool 


ModomicsSpeciesResult = Annotated[
    Union[ModomicsSpeciesList, ErrorMessage],
    strawberry.union("ModomicsSpeciesResult")
]