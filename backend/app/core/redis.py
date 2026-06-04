# app/core/redis.py
import redis.asyncio as redis
from typing import Optional

class RedisClient:
    def __init__(self):
        self.client: Optional[redis.Redis] = None

    def init_redis(self, host: str = "127.0.0.1", port: int = 6379, db: int = 0):
        # 创建异步连接池
        pool = redis.ConnectionPool.from_url(
            f"redis://{host}:{port}/{db}",
            encoding="utf-8",
            decode_responses=True,
            max_connections=20  # 根据你的组件并发数调整
        )
        self.client = redis.Redis(connection_pool=pool)

    async def close(self):
        if self.client:
            await self.client.close()

# 实例化全局单例
redis_manager = RedisClient()

# 提供一个便捷属性
def get_redis() -> redis.Redis:
    if redis_manager.client is None:
        raise Exception("Redis 尚未初始化，请在 main.py 调用 init_redis")
    return redis_manager.client
