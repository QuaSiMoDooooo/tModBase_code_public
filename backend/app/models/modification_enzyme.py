from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Integer
from app.core.database import Base

class ModificationEnzyme(Base):
    __tablename__ = "modification_enzyme"

    # 主键 ID (PRI)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # 修饰名称 (varchar 255)
    modification_name: Mapped[str] = mapped_column(String(255), nullable=True)
    
    # 酶名称 (varchar 255)
    enzyme_name: Mapped[str] = mapped_column(String(255), nullable=True)
    
    # 底物 (varchar 255)
    substrate: Mapped[str] = mapped_column(String(255), nullable=True)
    
    # 位置 (varchar 255)
    position: Mapped[str] = mapped_column(String(255), nullable=True)

    def to_dict(self):
        """辅助方法：将模型转换为字典"""
        return {
            "id": self.id,
            "modification_name": self.modification_name,
            "enzyme_name": self.enzyme_name,
            "substrate": self.substrate,
            "position": self.position
        }
