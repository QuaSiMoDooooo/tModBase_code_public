from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer, String
from app.core.database import Base

class SCE(Base):
    __tablename__ = "sce"

    # 主键 ID (int, PRI)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # 基础信息字段 (longtext 映射为 Text)
    raw_name: Mapped[str] = mapped_column(Text, nullable=True)
    db_name: Mapped[str] = mapped_column(Text, nullable=True)
    sequence_db: Mapped[str] = mapped_column(Text, nullable=True)
    structure: Mapped[str] = mapped_column(Text, nullable=True)
    sequence_alignment: Mapped[str] = mapped_column(Text, nullable=True)
    
    # 分类与特征字段 (varchar(255) 映射为 String(255))
    AA: Mapped[str] = mapped_column(String(255), nullable=True)
    anticodon: Mapped[str] = mapped_column(String(255), nullable=True)
    type: Mapped[str] = mapped_column(String(255), nullable=True)
    variants: Mapped[str] = mapped_column(String(255), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=True)
    
    # 物种信息 (longtext, Null: NO)
    species: Mapped[str] = mapped_column(Text, nullable=False)

    def to_dict(self):
        """辅助方法：将模型转换为字典"""
        return {
            "id": self.id,
            "raw_name": self.raw_name,
            "db_name": self.db_name,
            "sequence_db": self.sequence_db,
            "structure": self.structure,
            "sequence_alignment": self.sequence_alignment,
            "AA": self.AA,
            "anticodon": self.anticodon,
            "type": self.type,
            "variants": self.variants,
            "name": self.name,
            "species": self.species
        }
