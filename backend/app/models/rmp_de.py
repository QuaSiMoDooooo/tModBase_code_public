from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer, Float
from app.core.database import Base
from typing import Optional

class RmpDE(Base):
    __tablename__ = "rmp_de"

    # 主键 ID (int, PRI, 不允许为空)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # 蛋白或基因名称 (longtext)
    name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 差异倍数 log2FoldChange (float)
    logFC: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # 显著性 P-value (float)
    pvalue: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # 校正后的 P-value (float)
    adj_pvalue: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # 所属项目标识 (longtext)
    project: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    def to_dict(self):
        """辅助方法：将模型转换为字典，供 REST 接口调用"""
        return {
            "id": self.id,
            "name": self.name,
            "logFC": self.logFC,
            "pvalue": self.pvalue,
            "adj_pvalue": self.adj_pvalue,
            "project": self.project
        }
