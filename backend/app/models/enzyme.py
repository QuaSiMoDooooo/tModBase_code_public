from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer
from app.core.database import Base

class Enzyme(Base):
    __tablename__ = "enzyme"

    # 主键 ID，自增
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # UniProt 编号 (longtext)
    uniprot: Mapped[str] = mapped_column(Text, nullable=True)
    
    # 酶简称 (longtext)
    enz_name: Mapped[str] = mapped_column(Text, nullable=True)
    
    # 全称 (longtext)
    full_name: Mapped[str] = mapped_column(Text, nullable=True)
    
    # 类别 (longtext)
    category: Mapped[str] = mapped_column(Text, nullable=True)
    
    # 类型 (longtext)
    type: Mapped[str] = mapped_column(Text, nullable=True)

    def to_dict(self):
        """辅助方法：将模型转换为字典"""
        return {
            "id": self.id,
            "uniprot": self.uniprot,
            "enz_name": self.enz_name,
            "full_name": self.full_name,
            "category": self.category,
            "type": self.type
        }
