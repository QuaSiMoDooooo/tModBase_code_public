from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db 
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/get-dataset-entry", tags=["Dataset_entry"])

@router.get("/")
@uni_resp
async def get_all_data_entries(
    request: Request, # 👈 必須顯式加上這個參數，類型檢查器就不會報錯了
    db: AsyncSession = Depends(get_db)
):
    """REST 接口：获取全量数据集入口"""
    entries = await DatasetService.get_all_dataset_entries(db)
    return {
        "status": "success",
        "data": entries
    }