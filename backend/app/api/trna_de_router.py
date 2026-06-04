from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.models.trna_de import TrnaDE
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/get-trna-de", tags=["Analysis"])

@router.get("/{project}")
@uni_resp
async def get_trna_de_api(
    request: Request,
    project: str, 
    limit: int = Query(100, ge=1), 
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """重构原 Flask: /get-trna-de/<project>"""
    entities, total_count, error = await DatasetService.get_trna_de_data(
        db, project=project, limit=limit, offset=offset
    )
    
    if error:
        raise HTTPException(status_code=400, detail=str(error))
    
    # 使用 inspect 确保处理下划线字段名
    mapper = inspect(TrnaDE)
    results = [
        {attr.key: getattr(row, attr.key) for attr in mapper.column_attrs}
        for row in entities
    ]
    
    return {
        "status": "success",
        "total_count": total_count,
        "data": results,
        "has_more": (offset + len(results)) < total_count
    }
