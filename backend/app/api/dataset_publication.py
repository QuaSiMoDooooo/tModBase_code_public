from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.models.publication import Publication
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/get-dataset-publication", tags=["Publication"])

@router.get("/{name}")
@uni_resp
async def get_dataset_publication_api(
    request: Request,
    name: str, 
    limit: int = Query(10, ge=1, le=50), 
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """重构原 Flask: /get-dataset-publication/<name>"""
    rows, total_count, error = await DatasetService.get_dataset_publications_data(
        db, name=name, limit=limit, offset=offset
    )
    
    if error:
        raise HTTPException(status_code=400, detail=str(error))
    
    # 2. 获取 Publication 模型的映射器
    # mapper.column_attrs 拿到的才是类里定义的属性名 (如 tertiary_title)
    mapper = inspect(Publication)
    results = []
    for row in rows:
        # 1. 解构元组 (Service 返回的是 [(Pub, Rel), ...])
        pub_obj, rel_obj = row 

        
        # 3. 动态构造字典
        # attr.key 是 Python 属性名 (tertiary_title)
        # getattr(pub_obj, attr.key) 就能正常拿到值了
        data = {attr.key: getattr(pub_obj, attr.key) for attr in mapper.column_attrs}
        
        # 4. 合并关联表字段
        data["rel_id"] = rel_obj.id
        results.append(data)
    
    return {
        "status": "success",
        "total_count": total_count,
        "data": results,
        "has_more": (offset + len(results)) < total_count
    }
