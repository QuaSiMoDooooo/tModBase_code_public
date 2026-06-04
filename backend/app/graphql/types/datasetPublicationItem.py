from sqlalchemy import inspect
import strawberry
from typing import List, Any, Annotated, Optional, Union

from app.graphql.types.publication import PublicationType
from app.models.dataset_publication import DatasetPublication
from app.models.publication import Publication
from .base import BaseResponse, ErrorMessage


@strawberry.type
class DatasetPublicationItem:
    # --- 核心字段 (手動定義幾個常用的，方便 IDE 提示) ---
    rel_id: int
    accession: str

    tertiary_title: Optional[str] = None
    reference_type: Optional[str] = None
    author: Optional[str] = None
    year: Optional[str] = None
    title: Optional[str] = None
    priority: Optional[str] = None
    star: Optional[str] = None
    url: Optional[str] = None
    secondary_author: Optional[str] = None
    translated_secondary_author: Optional[str] = None
    secondary_title: Optional[str] = None
    translated_secondary_title: Optional[str] = None
    place_published: Optional[str] = None
    publisher: Optional[str] = None
    journal: Optional[str] = None
    volume: Optional[str] = None
    issue: Optional[str] = None
    number_of_volumns: Optional[str] = None
    number: Optional[str] = None
    pages: Optional[str] = None
    number_of_words: Optional[str] = None
    price: Optional[str] = None
    section: Optional[str] = None
    tertiary_author: Optional[str] = None
    translated_tertiary_author: Optional[str] = None
    translated_tertiary_title: Optional[str] = None
    cited_count: Optional[str] = None
    num_of_bibliographies: Optional[str] = None
    bibliographies: Optional[str] = None
    edition: Optional[str] = None
    doi: Optional[str] = None
    date_displayed: Optional[str] = None
    date: Optional[str] = None
    type_of_work: Optional[str] = None
    subsidiary_author: Optional[str] = None
    short_title: Optional[str] = None
    alternate_title: Optional[str] = None
    isbn_issn: Optional[str] = None
    original_publication: Optional[str] = None
    reprint_edition: Optional[str] = None
    reviewed_item: Optional[str] = None
    call_number: Optional[str] = None
    subject_category: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[str] = None
    bibtex_key: Optional[str] = None
    keywords: Optional[str] = None
    subject_headings: Optional[str] = None
    abstract: Optional[str] = None
    impact_factor: Optional[str] = None
    collection_scope: Optional[str] =None
    subject: Optional[str] = None
    memo: Optional[str] = None
    image: Optional[str] = None
    funding: Optional[str] = None
    author_affiliation: Optional[str] = None
    author_address: Optional[str] = None
    caption: Optional[str] = None
    translated_author: Optional[str] = None
    translated_title: Optional[str] = None
    translated_place_published: Optional[str] = None
    translated_publisher: Optional[str] = None
    database_provider: Optional[str] = None
    language: Optional[str] = None
    country: Optional[str] =None
    date_accessed: Optional[str] = None
    date_created: Optional[str] = None
    date_modified: Optional[str] = None
    custom_1: Optional[str] = None
    custom_2: Optional[str] = None
    custom_3: Optional[str] = None
    custom_4: Optional[str] = None
    custom_5: Optional[str] = None
    custom_integer_1: Optional[str] = None
    custom_integer_2: Optional[str] = None
    custom_integer_3: Optional[str] = None
    custom_integer_4: Optional[str] = None
    custom_integer_5: Optional[str] = None

    

    @classmethod
    def from_model(cls, pub: Publication, rel: DatasetPublication):
        """
        核心自動化映射：將 Publication 的 80 多個字段自動裝載到 Item 類
        """
        # 獲取這個 Strawberry 類定義的所有字段名
        allowed_fields = set(cls.__annotations__.keys())
        # 2. 💡 核心修复：定义需要手动处理、不进入 **pub_data 的字段
        # 这些字段在 return cls(...) 时会显式指定，所以不能出现在 pub_data 里
        exclude_fields = {"rel_id", "accession"}
        # 1. 獲取 Publication 模型的所有屬性名
        mapper = inspect(Publication)
        pub_data = {}
        
        for attr in mapper.column_attrs:
                        # 💡 只有當字段在 Strawberry 類中有定義時，才放入
            if attr.key in allowed_fields and attr.key not in exclude_fields:
                # 獲取屬性值 (如 title, abstract 等)
                pub_data[attr.key] = getattr(pub, attr.key)
            
        # 2. 創建實例並合併關聯表 ID
        return cls(
            rel_id=rel.id,
            accession=pub.accession,
            **pub_data  # 💡 這裡會自動匹配 80 個字段
        )

@strawberry.type
class DatasetPublicationList(BaseResponse):
    items: List[DatasetPublicationItem]
    total_count: int
    has_more: bool

DatasetPublicationResult = Annotated[
    Union[DatasetPublicationList, ErrorMessage],
    strawberry.union("DatasetPublicationResult")
]