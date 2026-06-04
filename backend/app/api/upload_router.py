from fastapi import APIRouter, Request, UploadFile, File, HTTPException
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService

router = APIRouter(tags=["Upload"])

@router.post("/uploader")
@uni_resp
async def uploader_api(
    request: Request,
    file: UploadFile = File(...)
):
    """
    重构原 Flask: /uploader
    """
    # 1. 核心修复：确保 filename 是字符串而不是 None
    filename = file.filename or ""

    # 2. 现在可以安全地使用 endswith
    if not filename.lower().endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    # 3. 调用 Service 处理
    result, error = await DatasetService.process_csv_upload(file)
    
    if error:
        raise HTTPException(status_code=500, detail=f"File processing failed: {str(error)}")
    
    return {
        "status": "success",
        "filename": filename,
        "data": result
    }


@router.get("/uploader")
@uni_resp
async def uploader_get_fail(
    request: Request
):
    """兼容原代码逻辑：GET 请求返回失败信息"""
    return "file uploaded failed"
