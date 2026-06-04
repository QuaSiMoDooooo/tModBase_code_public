from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer, Float
from app.core.database import Base
from typing import Optional

class TrnaDE(Base):
    __tablename__ = "trna_de"

    # 主键 ID (int, PRI)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # 名称 (longtext)
    name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 差异倍数 log2FoldChange (float)
    logFC: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # 显著性 P-value (float)
    pvalue: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # 校正后的 P-value (float)
    adj_pvalue: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # 所属项目 (longtext)
    project: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    def to_dict(self):
        """辅助方法：将模型转换为字典，方便 REST 接口快速序列化"""
        return {
            "id": self.id,
            "name": self.name,
            "logFC": self.logFC,
            "pvalue": self.pvalue,
            "adj_pvalue": self.adj_pvalue,
            "project": self.project
        }
