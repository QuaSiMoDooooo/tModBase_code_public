from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/get-trna-expression", tags=["TRNAExpression"])

@router.get("/{name}")
@uni_resp
async def get_trna_expression_api(
    request: Request,
    name: str, 
    limit: int = Query(100, ge=1), 
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """重构原 Flask: /get-trna-expression/<name>"""
    entities, total_count, error = await DatasetService.get_trna_expression_data(
        db, name=name, limit=limit, offset=offset
    )
    
    if error:
        raise HTTPException(status_code=400, detail=str(error))
    
    results = [
        {col.name: getattr(row, col.name) for col in row.__table__.columns}
        for row in entities
    ]
    
    return {
        "status": "success",
        "total_count": total_count,
        "data": results,
        "has_more": (offset + len(results)) < total_count
    }
