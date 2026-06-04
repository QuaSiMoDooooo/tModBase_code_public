from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService

# 定义前缀为 /get-modification-summary
router = APIRouter(prefix="/get-modification-summary", tags=["ModificationSummary"])

@router.get("/{name}")
@uni_resp
async def get_modification_summary_api(
    request: Request,
    name: str, 
    db: AsyncSession = Depends(get_db)
):
    """
    重构原 Flask 接口 /get-modification-summary/<name>
    1. 使用异步数据库查询
    2. 自动处理 ModificationEntry 模型的动态列
    """
    # 1. 调用 Service 层实现的按修饰名称精确匹配逻辑
    entries, total_count, error = await DatasetService.get_modification_summary_data(db, name)
    
    if error:
        # 如果 Service 返回错误，抛出 400 异常
        raise HTTPException(status_code=400, detail=str(error))
    
    # 2. 动态序列化：遍历模型列定义以获取所有字段 (mod_id, mod_name, mod_PubChem 等)
    results = []
    for row in entries:
        row_dict = {
            col.name: getattr(row, col.name) 
            for col in row.__table__.columns
        }
        results.append(row_dict)
    
    # 【新增】手动清除 entries 引用，帮助 GC 回收
    del entries

    # 3. 返回标准响应格式
    return {
        "status": "success",
        "total_count": total_count,
        "data": results
    }
