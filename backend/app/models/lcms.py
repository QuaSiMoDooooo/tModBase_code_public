from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer
from app.core.database import Base
from typing import Optional

class LCMS(Base):
    __tablename__ = "lcms"

    # 主键 index (int, PRI, auto_increment)
    index: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # 基础字段
    id_str: Mapped[Optional[str]] = mapped_column("ID", Text, nullable=True)
    species: Mapped[Optional[str]] = mapped_column("Species", Text, nullable=True)
    
    # 带斜杠的列名映射
    condition_stress: Mapped[Optional[str]] = mapped_column("Condition/Stress", Text, nullable=True)
    strain_cell_line: Mapped[Optional[str]] = mapped_column("Strain/Cell Line", Text, nullable=True)
    
    # 普通字段
    method: Mapped[Optional[str]] = mapped_column("Method", Text, nullable=True)
    pmid: Mapped[Optional[str]] = mapped_column("PMID", Text, nullable=True)
    
    # 带空格的长字段名映射
    change_trna_modification: Mapped[Optional[str]] = mapped_column(
        "Change of tRNA modification", Text, nullable=True
    )
    change_protein: Mapped[Optional[str]] = mapped_column(
        "Change of Protein", Text, nullable=True
    )

    def to_dict(self):
        """辅助方法：将模型转换为字典，方便 REST 接口调用并处理特殊列名"""
        return {
            "index": self.index,
            "ID": self.id_str,
            "Species": self.species,
            "Condition_Stress": self.condition_stress,
            "Strain_Cell_Line": self.strain_cell_line,
            "Method": self.method,
            "PMID": self.pmid,
            "Change_of_tRNA_modification": self.change_trna_modification,
            "Change_of_Protein": self.change_protein
        }
