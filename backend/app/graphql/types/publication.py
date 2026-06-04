from sqlalchemy import inspect
import strawberry
from typing import List, Any, Annotated, Optional, Union
from .base import BaseResponse, ErrorMessage




@strawberry.type
class PublicationType:
    # 1. 核心标识
    accession: str
    tertiary_title: Optional[str] = ""
    reference_type: Optional[str] = ""
    author: Optional[str] = ""
    year: Optional[str] = ""
    title: Optional[str] = ""
    priority: Optional[str] = ""
    star: Optional[str] = ""
    url: Optional[str] = ""
    secondary_author: Optional[str] = ""
    translated_secondary_author: Optional[str] = ""
    secondary_title: Optional[str] = ""
    translated_secondary_title: Optional[str] = ""
    place_published: Optional[str] = ""
    publisher: Optional[str] = ""
    journal: Optional[str] = ""
    volume: Optional[str] = ""
    issue: Optional[str] = ""
    number_of_volumes: Optional[str] = ""
    number: Optional[str] = ""
    pages: Optional[str] = ""
    number_of_words: Optional[str] = ""
    price: Optional[str] = ""
    section: Optional[str] = ""
    tertiary_author: Optional[str] = ""
    translated_tertiary_author: Optional[str] = ""
    translated_tertiary_title: Optional[str] = ""
    cited_count: Optional[str] = ""
    num_of_bibliographies: Optional[str] = ""
    bibliographies: Optional[str] = ""
    edition: Optional[str] = ""
    doi: Optional[str] = ""
    date_displayed: Optional[str] = ""
    date: Optional[str] = ""
    type_of_work: Optional[str] = ""
    subsidiary_author: Optional[str] = ""
    short_title: Optional[str] = ""
    alternate_title: Optional[str] = ""
    isbn_issn: Optional[str] = ""
    original_publication: Optional[str] = ""
    reprint_edition: Optional[str] = ""
    reviewed_item: Optional[str] = ""
    call_number: Optional[str] = ""
    subject_category: Optional[str] = ""
    category: Optional[str] = ""
    tags: Optional[str] = ""
    bibtex_key: Optional[str] = ""
    keywords: Optional[str] = ""
    subject_headings: Optional[str] = ""
    abstract: Optional[str] = ""
    impact_factor: Optional[str] = ""
    collection_scope: Optional[str] = ""
    subject: Optional[str] = ""
    memo: Optional[str] = ""
    image: Optional[str] = ""
    funding: Optional[str] = ""
    author_affiliation: Optional[str] = ""
    author_address: Optional[str] = ""
    caption: Optional[str] = ""
    translated_author: Optional[str] = ""
    translated_title: Optional[str] = ""
    translated_place_published: Optional[str] = ""
    translated_publisher: Optional[str] = ""
    database_provider: Optional[str] = ""
    language: Optional[str] = ""
    country: Optional[str] = ""
    date_accessed: Optional[str] = ""
    date_created: Optional[str] = ""
    date_modified: Optional[str] = ""
    custom_1: Optional[str] = ""
    custom_2: Optional[str] = ""
    custom_3: Optional[str] = ""
    custom_4: Optional[str] = ""
    custom_5: Optional[str] = ""
    custom_integer_1: Optional[str] = ""
    custom_integer_2: Optional[str] = ""
    custom_integer_3: Optional[str] = ""
    custom_integer_4: Optional[str] = ""
    custom_integer_5: Optional[str] = ""
    
    @classmethod
    def from_model(cls, data: Any) -> Optional["PublicationType"]:
        """
        核心修复：使用 SQLAlchemy inspect 获取 Python 属性名
        """
        if data is None:
            return None
            
        # 实例化 (accession 是必填的)
        accession_val = str(getattr(data, "accession", ""))
        instance = cls(accession=accession_val)
        
        # 获取 Publication 模型的映射器
        # 这能确保我们拿到的是 'tertiary_title' 而不是 'Tertiary Title'
        mapper = inspect(data.__class__)
        
        for attr in mapper.column_attrs:
            key = attr.key  # 拿到 Python 属性名，如 'title'
            
            # 关键点：不要用 hasattr，直接从类定义的 __annotations__ 中找
            # 这样能 100% 保证只给在 PublicationType 定义过的字段赋值
            if key in cls.__annotations__:
                val = getattr(data, key, None)
                # 统一转为字符串并处理 None 值
                setattr(instance, key, str(val) if val is not None else "")
            # 只有在 PublicationType 类里定义了的字段，我们才赋值
            # 这样可以防止 setattr 注入了字段但 GraphQL Schema 不认识的情况
            # if hasattr(instance, key):
            #     val = getattr(data, key, "")
            #     setattr(instance, key, str(val) if val is not None else "")
                
        return instance

