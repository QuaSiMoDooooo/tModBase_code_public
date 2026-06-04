from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService


router = APIRouter(prefix="/get-modification-entry", tags=["Modification"])

@router.get("/")
@uni_resp
async def get_all_modifications_api(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """重构原 /get-modification-entry"""
    entries, error = await DatasetService.get_modification_entry_data(db)
    
    if error:
        raise HTTPException(status_code=500, detail=str(error))
    
    # 转换为字典列表
    results = [
        {col.name: getattr(row, col.name) for col in row.__table__.columns}
        for row in entries
    ]
    
    return {
        "status": "success",
        "total_count": len(results),
        "data": results
    }
