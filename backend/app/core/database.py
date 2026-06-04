from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from typing import AsyncGenerator
import os

DATABASE_URL = os.getenv(
    "TMODBASE_DATABASE_URL",
    "mysql+asyncmy://tmodbase:tmodbase@127.0.0.1:3307/tmoddb",
)

# 创建异步引擎
engine = create_async_engine(
    DATABASE_URL, 
    pool_pre_ping=True, 
    pool_size=10, 
    max_overflow=20,
    pool_recycle=3600,
    pool_use_lifo=True,    # 优先使用最近回收的连接，减少空闲连接数    
    pool_reset_on_return='rollback'                      
)
# 创建异步 Session 工厂
AsyncSessionLocal = async_sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

# 依赖注入函数：FastAPI 会自动处理 Session 的关闭
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
        # try:
        #     yield session
        # finally:
        #     # 显式确保关闭，防止 IllegalStateChangeError
        #     await session.close()
