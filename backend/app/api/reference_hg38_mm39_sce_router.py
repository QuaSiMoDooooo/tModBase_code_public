from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService
from app.models.hg38 import HG38
from app.models.mm39 import MM39
from app.models.sce import SCE

router = APIRouter(tags=["Reference"])

# --- 路径 1: 人类 ---
@router.get("/get-hg38/{name}/")
@uni_resp
async def get_hg38_api(
    request: Request,
    name: str, 
    db: AsyncSession = Depends(get_db)
):
    data, error = await DatasetService.get_hg38_mm39_sce_reference_logic(db, HG38, "Homo sapiens", name)
    if error: raise HTTPException(status_code=400, detail=str(error))
    return data

# --- 路径 2: 酵母 ---
@router.get("/get-sce-ref/{name}/")
@uni_resp
async def get_sce_ref_api(
    request: Request,
    name: str, 
    db: AsyncSession = Depends(get_db)
):
    data, error = await DatasetService.get_hg38_mm39_sce_reference_logic(db, SCE, "Saccharomyces cerevisiae", name)
    if error: raise HTTPException(status_code=400, detail=str(error))
    return data

# --- 路径 3: 小鼠 ---
@router.get("/get-mm39/{name}/")
@uni_resp
async def get_mm39_api(
    request:Request,
    name: str, 
    db: AsyncSession = Depends(get_db)
):
    data, error = await DatasetService.get_hg38_mm39_sce_reference_logic(db, MM39, "Mus musculus", name)
    if error: raise HTTPException(status_code=400, detail=str(error))
    return data
