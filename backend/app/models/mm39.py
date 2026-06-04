from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer
from app.core.database import Base
from typing import Optional

class MM39(Base):
    __tablename__ = "mm39"

    # 主键 ID (int, PRI, 默认值为 0)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=0)
    
    # 以下字段均为 longtext 类型，在 SQLAlchemy 中对应 Text
    name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sequence: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sequence_db: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    structure: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sequence_alignment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    raw_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    species: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    AA: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    anticodon: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    type: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    variants: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    def to_dict(self):
        """辅助方法：将模型转换为字典，方便 REST 接口调用"""
        return {
            "id": self.id,
            "name": self.name,
            "sequence": self.sequence,
            "sequence_db": self.sequence_db,
            "structure": self.structure,
            "sequence_alignment": self.sequence_alignment,
            "comment": self.comment,
            "raw_name": self.raw_name,
            "species": self.species,
            "AA": self.AA,
            "anticodon": self.anticodon,
            "type": self.type,
            "variants": self.variants
        }
