from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import UnifiedResponse, uni_resp
from app.graphql.types.pseudoPeak import PseudoPeakResponse
from app.services.dataset_service import DatasetService


router = APIRouter(prefix="/analysis", tags=["PseudoAnalysis"])

@router.get("/get-pseudo-peak/{name}", response_model=UnifiedResponse)
@uni_resp
async def get_pseudo_peak(
    request: Request,
    name: str, 
    db: AsyncSession = Depends(get_db)
):
    data_dict, error = await DatasetService.get_pseudo_peak_data(db, name)
    if error:
        raise HTTPException(status_code=404, detail=error)
        # ✅ 核心修复：手动包装成符合 GraphQL 和协议的 items 结构
    # 这样装饰器处理后，data 字段里就会包含 items 和 total_count
    return {
        "items": data_dict,  # 这里 data_dict 包含 peak, ws, ratio
        "total_count": 1
    }
