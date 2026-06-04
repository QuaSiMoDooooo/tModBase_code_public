from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/get-related-publication", tags=["Publication"])

@router.get("/{name}")
@uni_resp
async def get_related_publication_api(
    request: Request,
    name: str, 
    limit: int = Query(10, ge=1, le=50), # 限制单次最大 50 条
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """
    重构原接口：支持 80+ 字段的全量扁平化输出
    """
    rows, total_count, error = await DatasetService.get_related_publication_data(
        db, enz_name=name, limit=limit, offset=offset
    )
    
    if error:
        raise HTTPException(status_code=400, detail=str(error))
    
    results = []
    for row in rows:
        # 1. 解构元组 (Service 返回的是 [(Publication, EnzymePublication), ...])
        pub_row, rel_row = row 
        
        # 2. 获取 Publication 模型定义的属性名
        # 不要通过 __table__ 拿，通过 mapper 拿属性 key (即下划线名)
        mapper = inspect(pub_row).mapper
        
        # 3. 构造返回字典
        # attr.expression.name 是数据库原名 ("Tertiary Title")
        # attr.key 是 Python 属性名 ("tertiary_title")
        data = {
            attr.expression.name: getattr(pub_row, attr.key) 
            for attr in mapper.column_attrs
        }
        
        # 4. 合并关联表字段
        data["rel_description"] = rel_row.description
        data["rel_enzyme_name"] = rel_row.enzyme_name
        
        results.append(data)
    
    return {
        "status": "success",
        "total_count": total_count,
        "data": results,
        "has_more": (offset + len(results)) < total_count
    }
