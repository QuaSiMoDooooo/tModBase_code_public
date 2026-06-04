



import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.lcms import LCMSList, LCMSResponse, LCMSType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService



@strawberry.type
class AllLcmsQuery:


    @strawberry.field(name="all_lcms")
    async def all_lcms(
        self, 
        info: strawberry.Info, 
        page: Optional[PaginationInput] = None
    ) -> LCMSResponse:
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 獲取 request 用於提取 trace_id 和 session

            limit = page.limit if page else 100
            offset = page.offset if page else 0

            # 1. 業務邏輯
            entries, total_count, error = await DatasetService.get_all_lcms_data(db, limit, offset)
            
            if error:
                return ErrorMessage(message=str(error), code="LCMS_FETCH_ERROR")

            # 2. [核心重構]：使用規範化埋點
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"

            asyncio.create_task(TrackingService.push_query_log(
                event="lcms_data_browse",
                trace_id=trace_id,
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(entries),
                request=request,  # 傳入 request 自動記錄 URL 和 Session
                metadata={
                    "limit": limit,
                    "offset": offset,
                    # 可以記錄前端勾選了哪些列，這對優化查詢極其重要
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            return LCMSList(
                items=[LCMSType.from_model(e) for e in entries],
                total_count=total_count,
                has_more=(offset + len(entries)) < total_count,
                trace_id=trace_id # 顯式傳入 trace_id
            )
        except Exception as e:
            return ErrorMessage(message=f"LCMS Resolver Error: {str(e)}")

