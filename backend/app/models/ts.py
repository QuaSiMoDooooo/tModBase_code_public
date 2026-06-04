from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer
from app.core.database import Base
from typing import Optional

class TS(Base):
    __tablename__ = "ts"

    # 主键 ID (int, PRI, 不允许为空)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # 以下字段均为 longtext 类型，在 SQLAlchemy 中对应 Text，且允许为 NULL (YES)
    tRF: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    tRNA: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    type: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    seq: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    tsRNAid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    startend: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    start: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    end: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mod: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    position: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    def to_dict(self):
        """辅助方法：将模型转换为字典，方便 REST 接口快速序列化"""
        return {
            "id": self.id,
            "tRF": self.tRF,
            "tRNA": self.tRNA,
            "type": self.type,
            "seq": self.seq,
            "tsRNAid": self.tsRNAid,
            "startend": self.startend,
            "start": self.start,
            "end": self.end,
            "name": self.name,
            "mod": self.mod,
            "position": self.position
        }
