from fastapi import APIRouter, Request, UploadFile, File, BackgroundTasks, HTTPException
from app.core.response import uni_resp
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/workflow", tags=["Snakemake"])

@router.post("/upload/{uuid}")
@uni_resp
async def trigger_pipeline(
    request: Request,
    uuid: str, 
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """
    接收 SRA 上传并触发 Snakemake 流程
    """
    # 1. 物理保存文件
    try:
        await DatasetService.save_and_prepare(file, uuid)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File save failed: {e}")

    # 2. 注册后台任务：执行耗时极长的生物信息流程
    # 这样接口会立刻返回，Snakemake 在后台跑
    background_tasks.add_task(DatasetService.run_pseudo_pipeline, uuid)

    return {
        "status": "success",
        "message": "File received. Snakemake pipeline started in background.",
        "uuid": uuid,
        "check_url": f"/api/v1/workflow/status/{uuid}" # 建议增加状态查询接口
    }

