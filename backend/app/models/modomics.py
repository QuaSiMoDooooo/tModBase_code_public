from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Text, Integer
from app.core.database import Base

class Modomics(Base):
    __tablename__ = "modomics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(Text, nullable=True)
    species: Mapped[str] = mapped_column(Text, nullable=True)
    modified_sequence: Mapped[str] = mapped_column(Text, nullable=True)

# --- 动态字段定义区 ---
# 1. 数字系列：-1, 1-76 (跳过0)
nums = ["-1"] + [str(i) for i in range(1, 77)]
# 2. 特殊字母系列
specials = ["17a", "20a", "20b"]
# 3. e系列：e1-e5, e11-e17, e21-e27
e_series = [f"e{i}" for i in range(1, 6)] + \
           [f"e{i}" for i in range(11, 18)] + \
           [f"e{i}" for i in range(21, 28)]

all_dynamic_columns = nums + specials + e_series

# 循环注入字段映射
for col_name in all_dynamic_columns:
    # 使用 setattr 动态给类添加属性，映射到数据库同名列
    setattr(Modomics, col_name, mapped_column(col_name, Text, nullable=True))
