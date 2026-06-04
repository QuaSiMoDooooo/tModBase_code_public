from fastapi import APIRouter, Depends, Request, UploadFile, File, Form, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService
from app.core.database import get_db

router = APIRouter(prefix="/analysis", tags=["Analysis"])

# --- 接口 1: 基于数据库已有数据集对比 (补全这个) ---
@router.get("/db-datasets")
@uni_resp
async def analyze_db_datasets(
    request: Request,
    datasetA: str = Query(..., description="数据集A的名称"),
    datasetB: str = Query(..., description="数据集B的名称"),
    mode: str = Query("intersection", description="计算模式: intersection, union, A-B, B-A"),
    db: AsyncSession = Depends(get_db)
):
    """从数据库加载指定 Dataset 进行位点对比分析"""
    results = await DatasetService.get_db_analysis(
        db, dataset_a=datasetA, dataset_b=datasetB, mode=mode
    )
    return {
        "status": "success", 
        "total": len(results),
        "data": results
    }

# --- 接口 2: 上传 CSV 对比 (原有接口) ---
@router.post("/upload-custom")
@uni_resp
async def upload_custom_csv(
    request: Request,
    mode: str = Form("intersection"),
    file: UploadFile = File(...)
):
    """用户上传 CSV 文件进行实时计算"""
    content = await file.read()
    results, datasetA, datasetB = await DatasetService.get_custom_csv_analysis_with_meta(content, mode)
    return {
        "status": "success", 
        "total": len(results),
        "datasetA": datasetA,
        "datasetB": datasetB,
        "data": results
    }
