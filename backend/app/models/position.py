from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer
from app.core.database import Base

class Position(Base):
    __tablename__ = "position"

    # 主键 ID (int, PRI, auto_increment)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # 位置 ID (longtext)
    position_id: Mapped[str] = mapped_column(Text, nullable=True)
    
    # 文本内容 (longtext)
    text: Mapped[str] = mapped_column(Text, nullable=True)

    def to_dict(self):
        """辅助方法：将模型转换为字典"""
        return {
            "id": self.id,
            "position_id": self.position_id,
            "text": self.text
        }
