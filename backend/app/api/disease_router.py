from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService


router = APIRouter(prefix="/get-disease", tags=["Disease"])

@router.get("/")
@uni_resp
async def get_disease_api(
    request: Request,
    limit: int = Query(100, ge=1), 
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """重构原 Flask: /get-disease"""
    entries, total_count, error = await DatasetService.get_all_disease_data(db, limit, offset)
    
    if error:
        raise HTTPException(status_code=500, detail=str(error))
    
    # 使用 .to_dict() 确保返回符合 2026 前端规范的 JSON 结构
    results = [row.to_dict() for row in entries]
    
    return {
        "status": "success",
        "total_count": total_count,
        "data": results,
        "has_more": (offset + len(results)) < total_count
    }
