from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService


router = APIRouter(prefix="/get-heatmap", tags=["HeatmapAnalysis"])

@router.get("/{dataset}/{base}/{gap}/rowname")
@uni_resp
async def get_heatmap_rowname_api(
    request: Request,
    dataset: str, 
    base: str, 
    gap: str, 
    db: AsyncSession = Depends(get_db)
):
    """
    重构原 Flask: /get-heatmap/<dataset>/<base>/<gap>/rowname
    1. 动态提取数据集修饰分布
    2. 执行层次聚类计算
    3. 返回排序后的行名列表供前端绘图使用
    """
    # 1. 调用 Service
    ordered_names, total_count, error = await DatasetService.get_heatmap_row_order(
        db, dataset, base, gap
    )
    
    if error:
        raise HTTPException(status_code=400, detail=str(error))
    
    # 2. 返回标准响应格式
    return {
        "status": "success",
        "total_count": total_count,
        "data": ordered_names
    }
