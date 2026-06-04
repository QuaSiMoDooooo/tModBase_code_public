from sqlalchemy import inspect
import strawberry
from typing import List, Any, Annotated, Optional, Union

from app.graphql.types.publication import PublicationType
from .base import BaseResponse, ErrorMessage


@strawberry.type
class RelatedPublicationType:
    # 关联描述 (来自 enzyme_publication)
    description: Optional[str] = ""
    # 文献详情对象 (来自 publication)
    publication_info: Optional[PublicationType]

    # ✅ 必须加上 @classmethod 装饰器
    @classmethod
    def from_joined_model(cls, pub_obj: Any, rel_obj: Any) -> "RelatedPublicationType":
        """
        核心工厂方法：
        pub_obj 是 Publication 模型实例
        rel_obj 是 EnzymePublication 模型实例
        """
        pub_info = PublicationType.from_model(pub_obj)

        return cls(
            description=getattr(rel_obj, "description", ""),
            # 调用 PublicationType 的转换逻辑
            publication_info=pub_info
        )


@strawberry.type
class RelatedPublicationList(BaseResponse):
    items: List[RelatedPublicationType]
    total_count: int
    has_more: bool

RelatedPublicationResult = Annotated[
    Union[RelatedPublicationList, ErrorMessage],
    strawberry.union("RelatedPublicationResult")
]
