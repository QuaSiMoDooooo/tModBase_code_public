from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import inspect
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService
from app.models.entity import Entity
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/get-trna-view", tags=["EntityView"])

@router.get("/{dataset}/{name}")
@uni_resp
async def get_trna_view_api(
    request: Request,
    dataset: str, 
    name: str, 
    db: AsyncSession = Depends(get_db)
):
    """
    重构原 Flask: /get-trna-view/<dataset>/<name>
    1. 动态获取 Entity 模型所有字段
    2. 返回符合 2026 标准的扁平化 JSON
    """
    entities, total_count, error = await DatasetService.get_trna_view_data(db, dataset, name)
    
    if error:
        raise HTTPException(status_code=400, detail=str(error))
    
    # 动态序列化：使用 inspect 映射器获取 Python 属性名
    results = []
    mapper = inspect(Entity).mapper
    
    for row in entities:
        # 提取所有列对应的值
        row_dict = {attr.key: getattr(row, attr.key) for attr in mapper.column_attrs}
        results.append(row_dict)
    
    return {
        "status": "success",
        "total_count": total_count,
        "data": results
    }
