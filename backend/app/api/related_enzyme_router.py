from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService

# 定义前缀为 /get-related-enzyme
router = APIRouter(prefix="/get-related-enzyme", tags=["EnzymeJoin"])

@router.get("/{name}")
@uni_resp
async def get_related_enzyme_api(
    request: Request,
    name: str, 
    limit: int = Query(100, ge=1), 
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """
    重构原 Flask 联合查询接口 /get-related-enzyme/<name>
    1. 使用异步数据库执行三表 JOIN (Enzyme, ModificationEnzyme, ModificationEntry)
    2. 支持分页 (limit, offset)
    3. 自动合并并返回来自不同模型的所有数据库列
    """
    # 1. 调用 Service 层实现的联合查询逻辑
    # 注意：Service 层返回的 rows 包含 (Enzyme, ModificationEnzyme) 元组
    rows, total_count, error = await DatasetService.get_related_enzyme_data(
        db, 
        mod_name=name, 
        limit=limit, 
        offset=offset
    )
    
    if error:
        # 如果 Service 执行出错，抛出 400 异常
        raise HTTPException(status_code=400, detail=str(error))
    
    # 2. 动态序列化与字段合并：将 JOIN 结果的多个模型字段扁平化为一个字典
    results = []
    for enzyme, mod_enz in rows:
        # 获取 Enzyme 表的所有列
        data = {
            col.name: getattr(enzyme, col.name) 
            for col in enzyme.__table__.columns
        }
        # 合并 ModificationEnzyme 表的所有列 (如 substrate, position)
        data.update({
            col.name: getattr(mod_enz, col.name) 
            for col in mod_enz.__table__.columns
        })
        results.append(data)
    
    # 3. 返回标准响应格式
    return {
        "status": "success",
        "total_count": total_count,
        "data": results,
        "has_more": (offset + len(results)) < total_count
    }
