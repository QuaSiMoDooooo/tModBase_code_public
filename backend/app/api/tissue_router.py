from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService

# 定义前缀和标签
router = APIRouter(prefix="/get-tissue", tags=["TissueAnalysis"])

@router.get("/{datasets}/{name}/{base}")
@uni_resp
async def get_tissue_api(
    request: Request,
    datasets: str, 
    name: str, 
    base: str, 
    db: AsyncSession = Depends(get_db)
):
    """
    重构原 Flask: /get-tissue/<datasets>/<name>/<base>
    1. 支持多数据集联合查询 (datasets 以分号分隔)
    2. 自动解析 per_mismatch 数组并根据 base 计算分值
    3. 返回适用于前端图表的坐标点数据
    """
    # 1. 调用 Service 层处理多表查询和 JSON 解析逻辑
    # 返回的 raw_data 格式为: [[dataset_info_json, pos_index, value], ...]
    raw_data, total_count, error = await DatasetService.get_tissue_analysis_data(
        db, 
        datasets=datasets, 
        name=name, 
        base=base
    )
    
    if error:
        # 如果 Service 执行出错，抛出 400 异常
        raise HTTPException(status_code=400, detail=str(error))
    
    # 2. 返回标准响应格式
    # 注意：此接口返回的是计算后的坐标点，故直接将 Service 的处理结果放入 data
    return {
        "status": "success",
        "total_count": total_count,
        "data": raw_data
    }

