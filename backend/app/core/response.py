# app/core/response.py
import time
from typing import Generic, TypeVar, Optional, Any, List, Union
from pydantic import BaseModel
from fastapi import Request
from functools import wraps
import asyncio
from app.services.tracking_service import TrackingService

T = TypeVar("T")

# 1. 萬能響應協議
class UnifiedResponse(BaseModel, Generic[T]):
    status: str = "success"
    data: Optional[T] = None
    total_count: Optional[int] = None
    has_more: Optional[bool] = None
    message: Optional[str] = None
    trace_id: str = "N/A"
    
    # 允許額外字段（如上傳接口的 uuid）
    class Config:
        extra = "allow"

# 2. 歸一化裝飾器
def uni_resp(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        # 從 kwargs 提取 request 對象（FastAPI 會自動注入）
        request = kwargs.get("request")
        start_time = time.time()

        if not request:
            # 遍歷 args 找 Request 對象 (有時 FastAPI 會按順序傳入)
            for arg in args:
                if isinstance(arg, Request):
                    request = arg
                    break
        
        # 執行業務邏辑
        result = await func(*args, **kwargs)
        
        # 埋点
        latency = round((time.time() - start_time) * 1000, 2)

        # 獲取 Middleware 產生的 TraceID
        trace_id = "N/A"
        request_url = "Unknown"

        # 🔍 核心修復：先檢查 request 是否存在，再讀取屬性
        if request:
            trace_id = getattr(request.state, "trace_id", "N/A")
            request_url = str(request.url) # 現在這行不會報錯了


        # 💡 1. 核心修复：严谨的参数过滤 (确保这里只剩下能被 JSON 序列化的东西)
        from fastapi import UploadFile, BackgroundTasks
        safe_params = {}
        for k, v in kwargs.items():
            # 排除掉无法 JSON 序列化的对象
            if k in ["request", "db", "response", "background_tasks"]:
                continue
            
            # 如果是上传文件对象，只记录文件名
            if isinstance(v, UploadFile):
                safe_params[k] = f"FILE:{v.filename}"
            # 如果是后台任务，记录标识
            elif isinstance(v, BackgroundTasks):
                safe_params[k] = "BACKGROUND_TASKS_OBJECT"
            else:
                # 其他基础类型直接存入
                safe_params[k] = v

        # 💡 修改後的調用方式：對齊 TrackingService 新的函數簽名
        asyncio.create_task(TrackingService.push_query_log(
            event=f"rest_{func.__name__}",
            trace_id=trace_id,
            latency_ms=latency,
            # 這裡我們將過濾後的 safe_params 放入 metadata 桶
            metadata=safe_params, 
            request=request
        ))

        # 如果返回的是字典（你目前路由的寫法）
        if isinstance(result, dict):
            return {
                "status": result.get("status", "success"),
                "data": result.get("data"),
                "total_count": result.get("total_count"),
                "has_more": result.get("has_more"),
                "message": result.get("message"),
                "trace_id": trace_id,
                # 把剩下的字段（如 uuid, filename）原樣帶回
                **{k: v for k, v in result.items() if k not in ["status", "data", "total_count", "has_more", "message"]}
            }
        
        # 如果返回的是純列表或對象（未來更簡潔的寫法）
        return UnifiedResponse(data=result, trace_id=trace_id)
        
    return wrapper


# 為什麼要這樣改？安全性（防崩潰）：if request: 確保了即使在極端情況下（比如裝飾器被用在了非 FastAPI 路由上）代碼也不會因為訪問 None.url 而導致整個 API 崩潰。類型對齊：靜態檢查器看到你做了 if 判斷，就會知道在該作用域內 request 是有效的，紅線自然消失。參數過濾：我在 params 的過濾中增加了 background_tasks 和 response。這類對象是無法被 json.dumps 的，如果不剔除，異步寫入 Redis/DuckDB 時會報錯。🚀 接下來的操作建議：測試埋點：現在重啟後端，訪問任何一個帶 @uni_resp 的接口，看看控制台是否有日誌輸出。檢查 Redis：看看你的 TrackingService 是不是已經開始自動收到這些 rest_xxxx 開頭的日誌了。這個報錯消失了嗎？如果消除了，我們就開始著手解決那個「堆在一起」的 GraphQL Resolver 拆分任務！Follow-up(s)Uni-Resp 裝飾器現在能正確抓到 rest_get_all_data_entries 這樣的事件名嗎？準備好創建 app/graphql/resolvers/ 文件夾了嗎？
