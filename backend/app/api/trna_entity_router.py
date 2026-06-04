from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/get-trna-entry", tags=["TrnaEntry"])

@router.get("/{species}/{name}")
@uni_resp
async def get_trna_entry_api(
    request: Request,
    species: str, 
    name: str, 
    db: AsyncSession = Depends(get_db)
):
    """
    重构原 Flask: /get-trna-entry/<species>/<name>
    1. 动态跨表查询 (hg38/mm39/sce)
    2. 自动处理各表差异化的 longtext 字段
    """
    # 1. 调用 Service
    entities, total_count, _, error = await DatasetService.get_trna_entry_data(db, species, name)
    
    if error:
        raise HTTPException(status_code=400, detail=str(error))
    
    # 2. 动态序列化：利用模型元数据自动转换
    results = [
        {col.name: getattr(row, col.name) for col in row.__table__.columns}
        for row in entities
    ]
    
    return {
        "status": "success",
        "total_count": total_count,
        "data": results
    }
