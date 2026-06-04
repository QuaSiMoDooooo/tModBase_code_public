from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService


router = APIRouter(prefix="/get-sce", tags=["SCE"])

@router.get("/")
@uni_resp
async def get_sce_api(
    request: Request,
    limit: int = Query(100, ge=1), 
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """重构原 Flask: /get-sce"""
    entries, total_count, error = await DatasetService.get_all_sce_data(db, limit, offset)
    
    if error:
        raise HTTPException(status_code=500, detail=str(error))
    
    # 动态字典转换，确保所有 longtext 字段正确返回
    results = [
        {col.name: getattr(row, col.name) for col in row.__table__.columns}
        for row in entries
    ]
    
    return {
        "status": "success",
        "total_count": total_count,
        "data": results,
        "has_more": (offset + len(results)) < total_count
    }
