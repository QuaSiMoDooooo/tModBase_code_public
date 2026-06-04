from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer
from app.core.database import Base

class DatasetEntry(Base):
    __tablename__ = "dataset_entry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    gse: Mapped[str] = mapped_column(Text, nullable=True)
    gsm: Mapped[str] = mapped_column(Text, nullable=True)
    technology: Mapped[str] = mapped_column(Text, nullable=True)
    species: Mapped[str] = mapped_column(Text, nullable=True)
    sample: Mapped[str] = mapped_column(Text, nullable=True)
    treatment: Mapped[str] = mapped_column(Text, nullable=True)
    dataset: Mapped[str] = mapped_column(Text, nullable=True)
    technology_class: Mapped[str] = mapped_column(Text, nullable=True)
    
    # 处理带问号的特殊列名
    under_construction: Mapped[int] = mapped_column("under_construction?", Integer, nullable=True)
    
    srr: Mapped[str] = mapped_column("SRR", Text, nullable=True)
    library_construction: Mapped[str] = mapped_column(Text, nullable=True)
    rt_enzyme: Mapped[str] = mapped_column(Text, nullable=True)
