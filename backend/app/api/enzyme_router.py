from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/get-enzyme", tags=["Enzyme"])

@router.get("/")
@uni_resp
async def get_all_enzymes_api(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    entries, error = await DatasetService.get_all_enzymes_data(db)
    
    if error:
        raise HTTPException(status_code=500, detail=str(error))
    
    # 动态序列化所有列 (uniprot, enz_name, full_name 等)
    results = [
        {col.name: getattr(row, col.name) for col in row.__table__.columns}
        for row in entries
    ]
    
    return {
        "status": "success",
        "total_count": len(results),
        "data": results
    }
