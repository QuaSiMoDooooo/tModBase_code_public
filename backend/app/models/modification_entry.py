from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer, String
from app.core.database import Base

class ModificationEntry(Base):
    __tablename__ = "modification_entry"

    # 主键 ID
    mod_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # 修饰简称 (如 m6A)
    mod_name: Mapped[str] = mapped_column(String(255), nullable=True)
    
    # 修饰全称
    mod_full_name: Mapped[str] = mapped_column(String(255), nullable=True)
    
    # 修饰类别
    mod_category: Mapped[str] = mapped_column(String(255), nullable=True)
    
    # PubChem 编号
    mod_PubChem: Mapped[str] = mapped_column(String(255), nullable=True)
    
    # 相关人类酶
    mod_related_enzyme_human: Mapped[str] = mapped_column(String(255), nullable=True)
    
    # 参考文献
    mod_reference: Mapped[str] = mapped_column(String(255), nullable=True)
    
    # 修饰位点 (如 A, U, C, G)
    mod_site: Mapped[str] = mapped_column(String(255), nullable=True)

    def to_dict(self):
        """方便快速转字典的辅助方法"""
        return {
            "mod_id": self.mod_id,
            "mod_name": self.mod_name,
            "mod_full_name": self.mod_full_name,
            "mod_category": self.mod_category,
            "mod_PubChem": self.mod_PubChem,
            "mod_related_enzyme_human": self.mod_related_enzyme_human,
            "mod_reference": self.mod_reference,
            "mod_site": self.mod_site,
        }
