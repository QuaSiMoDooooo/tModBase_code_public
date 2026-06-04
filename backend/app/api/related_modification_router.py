from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService


# 定义前缀为 /get-related-modification
router = APIRouter(prefix="/get-related-modification", tags=["ModificationJoin"])

@router.get("/{name}")
@uni_resp
async def get_related_modification_api(
    request: Request,
    name: str, 
    limit: int = Query(100, ge=1), 
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """
    重构原 Flask 联合查询接口 /get-related-modification/<name>
    1. 根据酶名称查询其相关的修饰列表
    2. 自动合并来自 ModificationEntry 和 ModificationEnzyme 的所有列
    """
    # 1. 调用 Service 层联合查询逻辑
    rows, total_count, error = await DatasetService.get_related_modification_data(
        db, 
        enz_name=name, 
        limit=limit, 
        offset=offset
    )
    
    if error:
        raise HTTPException(status_code=400, detail=str(error))
    
    # 2. 动态序列化与字段扁平化合并
    results = []
    for mod_entry, mod_enz in rows:
        # 获取 ModificationEntry 的所有列
        data = {
            col.name: getattr(mod_entry, col.name) 
            for col in mod_entry.__table__.columns
        }
        # 合并关联表 ModificationEnzyme 的字段 (substrate, position)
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
