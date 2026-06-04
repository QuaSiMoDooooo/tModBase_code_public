from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer
from app.core.database import Base
from typing import Optional

class PositionNew(Base):
    __tablename__ = "position_new"

    # 主键 (int, PRI)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # 业务字段 (全部为 longtext，映射为 Text)
    position_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    A: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    C: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    G: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    T: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    stop: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cov: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ref: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    dataset: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    def to_dict(self):
        """兼容原有逻辑的字典转换"""
        return {
            "id": self.id,
            "position_id": self.position_id,
            "A": self.A,
            "C": self.C,
            "G": self.G,
            "T": self.T,
            "stop": self.stop,
            "cov": self.cov,
            "ref": self.ref,
            "dataset": self.dataset,
        }
