from typing import Generic, TypeVar, Optional, Any, List 
from pydantic import BaseModel



T = TypeVar("T")

class UnifiedResponse(BaseModel, Generic[T]):
    status: str = "success"
    # 核心数据
    data: Optional[T] = None
    # 辅助信息 (兼容分页和上传)
    total_count: Optional[int] = None
    has_more: Optional[bool] = None
    message: Optional[str] = None
    trace_id: Optional[str] = None # 昨晚商定的 TraceID
    
    # 兼容特殊字段 (如 uuid, filename)
    extra: Optional[dict] = None 