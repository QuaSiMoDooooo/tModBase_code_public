from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService


router = APIRouter(prefix="/get-ts-to-mod", tags=["TS_Modification"])

@router.get("/")
@uni_resp
async def get_ts_to_mod_api(
    request: Request,
    limit: int = Query(100, ge=1), 
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """重构原 Flask: /get-ts-to-mod"""
    entries, total_count, error = await DatasetService.get_ts_modification_data(db, limit, offset)
    
    if error:
        raise HTTPException(status_code=500, detail=str(error))
    
    # 使用 .to_dict() 确保返回下划线命名的字段给前端
    results = [row.to_dict() for row in entries]
    
    return {
        "status": "success",
        "total_count": total_count,
        "data": results,
        "has_more": (offset + len(results)) < total_count
    }
