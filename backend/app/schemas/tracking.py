from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class QueryTrack(BaseModel):
    user_id: Optional[str] = "anonymous"
    dataset: str
    species: str
    selected_fields: List[str]  # 记录用户勾选了哪些字段（重要：大模型学习组件偏好的核心）
    result_count: int           # 结果集大小
    latency_ms: float           # 查询耗时
    timestamp: datetime = datetime.now()