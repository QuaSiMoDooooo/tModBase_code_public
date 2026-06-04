from sqlalchemy.orm import Mapped, mapped_column, reconstructor
from sqlalchemy import Text, Integer
from app.core.database import Base
# from typing import ClassVar

class Entity(Base):
    __tablename__ = "entity"

    # 【关键修改 1】：告诉 SQLAlchemy 允许类中存在没有被 Mapped[] 包裹的普通注解
    __allow_unmapped__ = True

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(Text, nullable=True)
    cov: Mapped[str] = mapped_column(Text, nullable=True)
    stop: Mapped[str] = mapped_column(Text, nullable=True)
    mismatch: Mapped[str] = mapped_column(Text, nullable=True)
    per_mismatch: Mapped[str] = mapped_column(Text, nullable=True)
    seq: Mapped[str] = mapped_column(Text, nullable=True)
    total: Mapped[str] = mapped_column(Text, nullable=True)
    counts: Mapped[str] = mapped_column(Text, nullable=True)
    per_counts: Mapped[str] = mapped_column(Text, nullable=True)
    cov_ng: Mapped[str] = mapped_column(Text, nullable=True)
    stop_ng: Mapped[str] = mapped_column(Text, nullable=True)
    mismatch_ng: Mapped[str] = mapped_column(Text, nullable=True)
    per_mismatch_ng: Mapped[str] = mapped_column(Text, nullable=True)
    raw_name: Mapped[str] = mapped_column(Text, nullable=True)
    dataset: Mapped[str] = mapped_column(Text, nullable=True)

    # row['modified_sequence'] 是动态塞进去的，如果不处理，
    # SQLAlchemy 对象在序列化时可能会丢失这个字段
    #为了确保你的 Entity 模型在经过 Service 层匹配后，能够顺畅地通过 FastAPI (REST) 和 Strawberry (GraphQL) 序列化输出，
    # 我们需要在 Model 层做一个“非持久化字段”的声明，并在 Service 层完成逻辑闭环。

    # 1. 显式声明动态属性（用于类型提示）
        # 【关键修改】：使用 ClassVar 声明，SQLAlchemy 会自动跳过这个字段的扫描
    # 这样既满足了类型提示，又不会触发 ORM 映射错误
    modified_sequence: str

    # 2. 当从数据库加载对象后，自动触发此方法初始化动态属性
    @reconstructor
    def init_on_load(self):
        self.modified_sequence = ""

    # 3. 兼容直接代码创建对象的情况
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.modified_sequence = ""

#         关键改动说明：
# 移除 @property：在 ORM 对象上使用 property 往往会导致 Pydantic 序列化困难（除非开启 from_attributes=True 并显式包含该字段）。直接作为普通属性 self.modified_sequence 赋值，在性能和兼容性上更好。
# @reconstructor 钩子：SQLAlchemy 在查询返回结果并实例化对象时，不调用 __init__。使用这个装饰器可以确保当你执行 db.execute(select(Entity)) 时，每个对象都自带一个空的 modified_sequence 字符串，防止 AttributeError。
# 类型对齐：在 GraphQL 的 EntityType 定义中，确保有一个同名的 modified_sequence: str 字段，Strawberry 会自动从这个实例属性中取值
