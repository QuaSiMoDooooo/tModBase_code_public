from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/get-heatmap", tags=["Heatmapdata"])

@router.get("/{dataset}/{base}/{gap}")
@uni_resp
async def get_heatmap_api(
    request: Request,
    dataset: str, 
    base: str, 
    gap: str, 
    db: AsyncSession = Depends(get_db)
):
    """
    重构原 Flask: /get-heatmap/<dataset>/<base>/<gap>
    返回点位数组 [[pos, name, value], ...]
    """
    # 1. 调用 Service 获取计算后的点位列表
    result_list, _, error = await DatasetService.get_heatmap_data(
        db, dataset, base, gap
    )
    
    if error:
        raise HTTPException(status_code=400, detail=str(error))
    
    # 2. 返回原生 list 格式 (与旧版前端绘图逻辑 100% 兼容)
    return result_list
