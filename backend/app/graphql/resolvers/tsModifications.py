

import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.tsModification import TsModificationList, TsModificationResponse, TsModificationType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService

# app/graphql/resolvers/ts_modification.py

@strawberry.type
class TsModificationsQuery:

    @strawberry.field(name="ts_modifications")
    async def ts_modifications(
        self, 
        info: strawberry.Info, 
        page: Optional[PaginationInput] = None
    ) -> TsModificationResponse:
        """獲取時序修飾數據列表"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取請求上下文
            
            limit = page.limit if page else 100
            offset = page.offset if page else 0
            
            # 2. 執行業務邏輯
            entries, total_count, error = await DatasetService.get_ts_modification_data(db, limit, offset)
            
            if error:
                return ErrorMessage(message=str(error), code="TS_MOD_FETCH_ERROR")

            # 3. [核心重構]：規範化埋點
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            selected_cols = get_selected_columns(info)

            asyncio.create_task(TrackingService.push_query_log(
                event="ts_modification_browse",      # 統一事件名
                trace_id=trace_id,                   # 鏈路追蹤
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(entries),
                request=request,                     # 自動記錄 Session/URL
                metadata={                           # 業務元數據桶
                    "limit": limit,
                    "offset": offset,
                    "data_domain": "time_series_mod",
                    "selected_fields": selected_cols 
                }
            ))

            # 4. 返回數據 (確保 TsModificationList 繼承了 BaseResponse)
            return TsModificationList(
                items=[TsModificationType.from_model(e) for e in entries],
                total_count=total_count,
                has_more=(offset + len(entries)) < total_count,
                trace_id=trace_id # 顯式透傳 trace_id
            )
        except Exception as e:
            return ErrorMessage(
                message=f"TsMod Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )
