from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/get-dataset-view", tags=["Dataset_View"])

@router.get("/{dataset}")
@uni_resp
async def get_dataset_view(
    request: Request,
    dataset: str, 
    db: AsyncSession = Depends(get_db)
):
    entities, error = await DatasetService.get_dataset_view_data(db, dataset)
    
    if error:
        raise HTTPException(status_code=400, detail=error)
    
    # 建议：使用 Pydantic Schema 进行序列化，这里为了演示直接返回
    return {
        "status": "success",
        "data": entities
    }