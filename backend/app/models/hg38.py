from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer
from app.core.database import Base

class HG38(Base):
    __tablename__ = "hg38"

    # 主键 ID (int, PRI, 默认值为 0)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=0)
    
    # 以下字段均为 longtext 类型，在 SQLAlchemy 中对应 Text
    name: Mapped[str] = mapped_column(Text, nullable=True)
    sequence: Mapped[str] = mapped_column(Text, nullable=True)
    ID_db: Mapped[str] = mapped_column(Text, nullable=True)
    sequence_db: Mapped[str] = mapped_column(Text, nullable=True)
    structure: Mapped[str] = mapped_column(Text, nullable=True)
    sequence_alignment: Mapped[str] = mapped_column(Text, nullable=True)
    comment: Mapped[str] = mapped_column(Text, nullable=True)
    raw_name: Mapped[str] = mapped_column(Text, nullable=True)
    species: Mapped[str] = mapped_column(Text, nullable=True)
    AA: Mapped[str] = mapped_column(Text, nullable=True)
    anticodon: Mapped[str] = mapped_column(Text, nullable=True)
    type: Mapped[str] = mapped_column(Text, nullable=True)
    variants: Mapped[str] = mapped_column(Text, nullable=True)

    def to_dict(self):
        """辅助方法：将模型转换为字典，方便 REST 接口调用"""
        return {
            "id": self.id,
            "name": self.name,
            "sequence": self.sequence,
            "ID_db": self.ID_db,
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
