from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer
from app.core.database import Base
from typing import Optional

class EnzymePublication(Base):
    __tablename__ = "enzyme_publication"

    # 主键 ID (int, PRI, 不允许为空)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # 以下字段均为 longtext 类型，在 SQLAlchemy 中对应 Text
    # PubMed ID
    PMID: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 酶名称
    enzyme_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 描述信息
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    def to_dict(self):
        """辅助方法：将模型转换为字典，方便 REST 接口序列化"""
        return {
            "id": self.id,
            "PMID": self.PMID,
            "enzyme_name": self.enzyme_name,
            "description": self.description
        }
