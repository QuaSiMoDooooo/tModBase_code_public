import asyncio

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db 
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService

router = APIRouter(tags=["collect-log"])

@router.post("/collect-log/")
async def collect_frontend_log(request: Request, db: AsyncSession = Depends(get_db)):
    # 接收前端传来的 logData
    data = await request.json()
    
    # 直接写入统一日志表
    asyncio.create_task(TrackingService.push_query_log(
        event=data.get("event", "frontend_event"),
        trace_id=data.get("traceId", "N/A"),
        latency_ms=data.get("payload", {}).get("duration", 0), # 提取前端传的耗时
        request=request,
        metadata={
            "session_id": data.get("session_id"),
            "frontend_url": data.get("url"),
            "payload": data.get("payload")
        }
    ))
    return {"status": "success"}
