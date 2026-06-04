from fastapi import APIRouter, Depends, HTTPException, Query,Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService
from sqlalchemy import inspect


# 定义前缀为 /get-dataset-summary
router = APIRouter(prefix="/get-dataset-summary", tags=["Dataset"])

@router.get("/{name}")
@uni_resp
async def get_dataset_summary_api(
    request: Request,
    name: str, 
    db: AsyncSession = Depends(get_db)
):
    """
    重构原 Flask 接口 /get-dataset-summary/<name>
    """
    # 1. 调用 Service
    entries, total_count, error = await DatasetService.get_dataset_summary_data(db, name)
    
    if error:
        raise HTTPException(status_code=400, detail=str(error))
    
    # 2. 序列化 (DatasetEntry 字段通常是固定的)
    results = [
        {c.key: getattr(row, c.key) for c in inspect(row).mapper.column_attrs}
        for row in entries
    ]
    
    # 3. 返回标准响应
    return {
        "status": "success",
        "total_count": total_count,
        "data": results
    }
