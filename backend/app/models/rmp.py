from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer
from app.core.database import Base
from typing import Optional

class RMP(Base):
    __tablename__ = "rmp"

    # 主键 index (int, PRI, 不允许为空)
    index: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # 基础信息字段 (longtext 映射为 Text)
    project: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    id: Mapped[Optional[str]] = mapped_column(Text, nullable=True) # 注意这里是表中的 id 字段
    symbol: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 数据字段 (longtext)
    tumor: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    tumor_sample: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    normal: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    normal_sample: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    def to_dict(self):
        """辅助方法：将模型转换为字典，方便 REST 接口调用"""
        return {
            "index": self.index,
            "project": self.project,
            "id": self.id,
            "symbol": self.symbol,
            "tumor": self.tumor,
            "tumor_sample": self.tumor_sample,
            "normal": self.normal,
            "normal_sample": self.normal_sample,
        }
