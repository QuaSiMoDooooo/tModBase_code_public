from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer
from app.core.database import Base
from typing import Optional

class TsModification(Base):
    __tablename__ = "ts_modification"

    # 主键 ID (int, PRI, auto_increment)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # tRNA 字段
    tRNA: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 包含空格的字段，使用显式名称映射
    modification_enzyme: Mapped[Optional[str]] = mapped_column("Modification Enzyme", Text, nullable=True)
    modification_site: Mapped[Optional[str]] = mapped_column("Modification Site", Text, nullable=True)
    modification_type: Mapped[Optional[str]] = mapped_column("Modification Type", Text, nullable=True)
    
    # 其他字段
    species: Mapped[Optional[str]] = mapped_column("Species", Text, nullable=True)
    mechanism: Mapped[Optional[str]] = mapped_column("Mechanism", Text, nullable=True)
    references: Mapped[Optional[str]] = mapped_column("References", Text, nullable=True)

    def to_dict(self):
        """辅助方法：将模型转换为字典，方便序列化"""
        return {
            "id": self.id,
            "tRNA": self.tRNA,
            "modification_enzyme": self.modification_enzyme,
            "modification_site": self.modification_site,
            "modification_type": self.modification_type,
            "species": self.species,
            "mechanism": self.mechanism,
            "references": self.references
        }
