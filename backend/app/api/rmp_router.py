from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import inspect
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService
from app.models.rmp import RMP

router = APIRouter(prefix="/get-rmp", tags=["RMPExpression"])

@router.get("/{name}")
@uni_resp
async def get_rmp_api(
    request: Request,
    name: str, 
    limit: int = Query(100, ge=1), 
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """
    重构原 Flask: /get-rmp/<name>
    1. 使用异步数据库查询
    2. 使用 inspect 映射器动态序列化
    """
    entities, total_count, error = await DatasetService.get_rmp_data(
        db, symbol=name, limit=limit, offset=offset
    )
    
    if error:
        raise HTTPException(status_code=400, detail=str(error))
    
    # 动态序列化：确保处理 longtext 和 None 值
    results = []
    mapper = inspect(RMP)
    for row in entities:
        # 使用 Python 属性名作为 Key
        row_dict = {attr.key: getattr(row, attr.key) for attr in mapper.column_attrs}
        results.append(row_dict)
    
    return {
        "status": "success",
        "total_count": total_count,
        "data": results,
        "has_more": (offset + len(results)) < total_count
    }
