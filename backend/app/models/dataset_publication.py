from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Integer
from app.core.database import Base
from typing import Optional

class DatasetPublication(Base):
    __tablename__ = "dataset_publication"

    # 主键 ID (int, PRI, 不能为空)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # 数据集名称 (对应 dataset_entry 或 entity 表中的 dataset 字段)
    name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # 文献标识码 (对应 publication 表中的 accession 字段)
    PMID: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    def to_dict(self):
        """辅助方法：将模型转换为字典，方便 REST 接口序列化"""
        return {
            "id": self.id,
            "name": self.name,
            "PMID": self.PMID
        }
