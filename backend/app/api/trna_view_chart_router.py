from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService

# 定义前缀为 /get-trna-view-chart
router = APIRouter(prefix="/get-trna-view-chart", tags=["Entity"])

@router.get("/{name}/{dataset}")
@uni_resp
async def get_trna_view_chart_api(
    request: Request,
    name: str, 
    dataset: str, 
    db: AsyncSession = Depends(get_db)
):
    """
    重构原 Flask 接口 /get-trna-view-chart/<name>/<dataset>
    """
    # 1. 调用 Service
    entities, total_count, error = await DatasetService.get_trna_view_chart_data(db, name, dataset)
    
    if error:
        raise HTTPException(status_code=400, detail=str(error))
    
    # 2. 动态序列化所有字段 (EntityType 对应的 Entity 模型字段)
    # 使用 row.__table__.columns 确保所有字段（包括 coverage, mismtach 等）都被返回
    results = [
        {col.name: getattr(row, col.name) for col in row.__table__.columns}
        for row in entities
    ]
    
    # 3. 返回标准响应格式
    return {
        "status": "success",
        "total_count": total_count,
        "data": results
    }
