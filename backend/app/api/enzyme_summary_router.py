from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService


# 定义前缀为 /get-enzyme-summary
router = APIRouter(prefix="/get-enzyme-summary", tags=["EnzymeSummary"])

@router.get("/{name}")
@uni_resp
async def get_enzyme_summary_api(
    request: Request,
    name: str, 
    db: AsyncSession = Depends(get_db)
):
    """
    重构原 Flask 接口 /get-enzyme-summary/<name>
    """
    # 1. 调用 Service
    entries, total_count, error = await DatasetService.get_enzyme_summary_data(db, name)
    
    if error:
        raise HTTPException(status_code=400, detail=str(error))
    
    # 2. 动态序列化所有字段
    results = [
        {col.name: getattr(row, col.name) for col in row.__table__.columns}
        for row in entries
    ]
    
    # 3. 返回标准响应格式
    return {
        "status": "success",
        "total_count": total_count,
        "data": results
    }
