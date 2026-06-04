from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService

# 定义前缀为 /get-modomics
router = APIRouter(prefix="/get-modomics", tags=["Modomics"])

@router.get("/{name}")
@uni_resp
async def get_modomics_name(
    request: Request,
    name: str, 
    limit: int = Query(100, ge=1), 
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """
    重构原 Flask 接口 /get-modomics/<name>
    1. 使用异步数据库查询
    2. 支持分页 (limit, offset)
    3. 自动处理 Modomics 模型的 100+ 动态列
    """
    # 1. 调用 Service 层实现的精确匹配逻辑 (OR 组合匹配分号)
    entities, total_count, error = await DatasetService.get_modomics_name_data(
        db, 
        name=name, 
        limit=limit, 
        offset=offset
    )
    
    if error:
        # 如果 Service 返回了错误，抛出 400 或 500
        raise HTTPException(status_code=400, detail=str(error))
    
    # 2. 动态序列化：将 SQLAlchemy 对象转换为字典
    # 因为 Modomics 有动态 setattr 的列，使用这种方式可以自动抓取所有字段
    results = []
    for row in entities:
        # 遍历模型定义的所有数据库列名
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
