from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService

# 定义前缀为 /get-modomics-by-species
router = APIRouter(prefix="/get-modomics-by-species", tags=["Modomics"])

@router.get("/{species}")
@uni_resp
async def get_modomics_species(
    request: Request,
    species: str, 
    limit: int = Query(100, ge=1), 
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """
    重构原 Flask 接口 /get-modomics-by-species/<species>
    1. 使用异步数据库查询
    2. 支持分页 (limit, offset)
    3. 自动遍历并返回 Modomics 模型中的 100+ 动态列
    """
    # 1. 调用 Service 层实现的物种过滤逻辑
    entities, total_count, error = await DatasetService.get_modomics_species_data(
        db, 
        species=species, 
        limit=limit, 
        offset=offset
    )
    
    if error:
        # 如果 Service 返回错误，抛出 400 异常
        raise HTTPException(status_code=400, detail=str(error))
    
    # 2. 动态序列化：遍历模型列定义以获取所有动态注入的字段 (-1, 1-76, e系列等)
    results = []
    for row in entities:
        row_dict = {
            col.name: getattr(row, col.name) 
            for col in row.__table__.columns
        }
        results.append(row_dict)
    
    # 3. 返回标准响应格式
    return {
        "status": "success",
        "total_count": total_count,
        "data": results,
        "has_more": (offset + len(results)) < total_count
    }
