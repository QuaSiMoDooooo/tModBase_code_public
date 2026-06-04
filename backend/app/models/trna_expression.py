from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer
from app.core.database import Base

class TrnaExpression(Base):
    __tablename__ = "trna_expression"

    # 字段 f1 (int)，由于没有明确的主键标识，暂时将其设为 primary_key 
    # 如果数据库中有其他隐藏主键，请告知
    f1: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # 项目名称 (longtext)
    project: Mapped[str] = mapped_column(Text, nullable=True)
    
    # 名字 (longtext)
    name: Mapped[str] = mapped_column(Text, nullable=True)
    
    # 肿瘤相关数据 (longtext)
    tumor: Mapped[str] = mapped_column(Text, nullable=True)
    
    # 肿瘤样本 (longtext)
    tumor_sample: Mapped[str] = mapped_column(Text, nullable=True)
    
    # 正常对照数据 (longtext)
    normal: Mapped[str] = mapped_column(Text, nullable=True)
    
    # 正常样本 (longtext)
    normal_sample: Mapped[str] = mapped_column(Text, nullable=True)

    def to_dict(self):
        """辅助方法：将模型转换为字典"""
        return {
            "f1": self.f1,
            "project": self.project,
            "name": self.name,
            "tumor": self.tumor,
            "tumor_sample": self.tumor_sample,
            "normal": self.normal,
            "normal_sample": self.normal_sample,
        }
