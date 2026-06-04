from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer
from app.core.database import Base
from typing import Optional

class Disease(Base):
    __tablename__ = "disease"

    # 主键 ID (int, PRI, auto_increment)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # 基础字段
    category: Mapped[Optional[str]] = mapped_column("Category", Text, nullable=True)
    disease_name: Mapped[Optional[str]] = mapped_column("Disease", Text, nullable=True)
    gene: Mapped[Optional[str]] = mapped_column("Gene", Text, nullable=True)
    
    # 带空格的列名映射
    rna_modification: Mapped[Optional[str]] = mapped_column("RNA modification", Text, nullable=True)
    trna_species: Mapped[Optional[str]] = mapped_column("tRNA species", Text, nullable=True)
    
    # 包含特殊字符 '/' 和空格的列名
    modification_enzyme_info: Mapped[Optional[str]] = mapped_column(
        "Modification/ Modification Enzyme", Text, nullable=True
    )
    
    # 其他字段
    mechanism: Mapped[Optional[str]] = mapped_column("Mechanism", Text, nullable=True)
    pmid: Mapped[Optional[str]] = mapped_column("PMID", Text, nullable=True)
    comments: Mapped[Optional[str]] = mapped_column("Comments", Text, nullable=True)
    source: Mapped[Optional[str]] = mapped_column("source", Text, nullable=True)

    def to_dict(self):
        """辅助方法：将模型转换为字典，解决特殊列名在前端的显示问题"""
        return {
            "id": self.id,
            "category": self.category,
            "disease": self.disease_name,
            "gene": self.gene,
            "rna_modification": self.rna_modification,
            "trna_species": self.trna_species,
            "modification_enzyme": self.modification_enzyme_info,
            "mechanism": self.mechanism,
            "pmid": self.pmid,
            "comments": self.comments,
            "source": self.source
        }
