from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import inspect
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService
from app.models.entity import Entity
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/get-dataset-views", tags=["DatasetViews"])

@router.get("/")
@uni_resp
async def get_dataset_views_api(
    request: Request,
    limit: int = Query(100, ge=1, le=1000), 
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """
    重构原 Flask: /get-dataset-views
    1. 强制分页保护，单次上限 1000 条
    2. 动态映射所有 Entity 字段
    """
    entities, total_count, error = await DatasetService.get_all_dataset_views_data(
        db, limit=limit, offset=offset
    )
    
    if error:
        raise HTTPException(status_code=500, detail=str(error))
    
    # 动态序列化：保持“下划线保卫战”成果，使用 Python 属性名
    results = []
    mapper = inspect(Entity).mapper
    for row in entities:
        row_dict = {attr.key: getattr(row, attr.key) for attr in mapper.column_attrs}
        results.append(row_dict)
    
    return {
        "status": "success",
        "total_count": total_count,
        "data": results,
        "has_more": (offset + len(results)) < total_count
    }
