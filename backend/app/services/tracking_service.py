# 利用 Redis 作为缓冲区，避免直接写数据库导致主线程阻塞。
# app/services/tracking_service.py
import json
import time
from datetime import datetime
from typing import Any, Dict, cast, Optional
from app.core.redis import get_redis
from redis.asyncio import Redis 


# 💡 定義一個安全序列化函數
def json_serializable_default(obj):
    """處理 JSON 無法識別的對象（如 UploadFile, datetime, set）"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    # 如果是對象，嘗試轉為字符串，防止崩潰
    return f"<{type(obj).__name__} object at {id(obj)}>"


class TrackingService:
    @staticmethod
    async def push_query_log(
        event: str,                      # 强制：事件名
        trace_id: str = "N/A",           # 强制：链路追踪 ID
        latency_ms: float = 0,           # 强制：耗时
        status: str = "success",         # 强制：状态
        data_count: int = 0,             # 建议：返回条数
        metadata: Optional[Dict] = None, # 核心：业务特有参数（dataset, species, limit 等）
        request: Any = None              # 可选：从 Request 提取 session/url
    ):
        """
        [工业级规范] 异步将埋点数据推送到 Redis 队列
        所有不规范的字段现在统一收入 metadata 桶中
        """
        redis = cast(Redis, get_redis())
        if redis is None: return

        # 1. 构造【标准主干】
        payload = {
            "event": event,
            "trace_id": trace_id,
            "timestamp": datetime.now().isoformat(),
            "latency_ms": latency_ms,
            "status": status,
            "data_count": data_count,
            "metadata": metadata or {}, # 所有的业务差异化字段都在这里
        }

        # 2. 自动补充环境信息
        if request:
            payload["url"] = str(request.url)
            payload["session_id"] = request.headers.get("X-Session-Id", "N/A")

        try:
            # 💡 核心修復：增加 default=json_serializable_default
            # 這樣即使 metadata 裡混進了 UploadFile，它也會被轉成字符串而不是直接報錯
            data_str = json.dumps(
                payload, 
                ensure_ascii=False, 
                default=json_serializable_default # 👈 最強防禦
            )
            # 使用列表左推，Redis 作为高性能缓冲区
            await getattr(redis, "lpush")("llm_training_data", data_str)
        except Exception as e:
            print(f"[TRACKING ERROR] Redis 写入失败: {e}")


