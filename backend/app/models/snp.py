from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text
from app.core.database import Base
from typing import Optional

class SNP(Base):
    __tablename__ = "snp"

    # SQLAlchemy 要求必须有主键。截图中未见 PRI 标识，暂时将 f1 设为主键。
    # 如果该表有隐藏的自增 ID 字段，请告知我进行修改。
    f1: Mapped[str] = mapped_column(Text, primary_key=True)
    
    # 以下字段均为 longtext，对应 SQLAlchemy 的 Text
    V1: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    child: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    modification: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    chr: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    position: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rs: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    type: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    Allele: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    chrpos: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    def to_dict(self):
        """辅助方法：将模型转换为字典"""
        return {
            "f1": self.f1,
            "V1": self.V1,
            "parent": self.parent,
            "child": self.child,
            "modification": self.modification,
            "chr": self.chr,
            "position": self.position,
            "rs": self.rs,
            "type": self.type,
            "Allele": self.Allele,
            "chrpos": self.chrpos,
        }
