from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService


router = APIRouter(prefix="/get-position", tags=["Position"])

@router.get("/{species}")
@uni_resp
async def get_position_api(
    request: Request,
    species: str, 
    limit: int = Query(100, ge=1), 
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """重构原 Flask: /get-position/<species>"""
    entities, total_count, error = await DatasetService.get_species_position_data(
        db, species=species, limit=limit, offset=offset
    )
    
    if error:
        raise HTTPException(status_code=400, detail=str(error))
    
    return {
        "status": "success",
        "total_count": total_count,
        "data": [row.to_dict() for row in entities],
        "has_more": (offset + len(entities)) < total_count
    }
