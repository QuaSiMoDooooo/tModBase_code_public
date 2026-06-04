


import asyncio
import time

import strawberry

from app.graphql.types.base import ErrorMessage
from app.graphql.types.entity import DatasetEntityResult, EntityList, EntityType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService

# app/graphql/resolvers/views.py

@strawberry.type
class TrnaViewQuery:
     
    @strawberry.field(name="trna_view")
    async def trna_view(
        self, 
        info: strawberry.Info, 
        dataset: str, 
        name: str
    ) -> DatasetEntityResult: 
        """獲取特定 tRNA 在特定數據集下的詳細視圖數據"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取請求上下文

            # 2. 執行業務邏輯
            entities, total_count, error = await DatasetService.get_trna_view_data(db, dataset, name)
            
            if error:
                return ErrorMessage(message=str(error), code="VIEW_QUERY_ERROR")

            # 3. [核心重構]：規範化埋點
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            selected_cols = get_selected_columns(info)

            asyncio.create_task(TrackingService.push_query_log(
                event="trna_view_query",             # 統一事件名
                trace_id=trace_id,                   # 鏈路追蹤
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=total_count,
                request=request,                     # 自動記錄 Session/URL
                metadata={                           # 業務元數據桶
                    "dataset": dataset,
                    "trna_name": name,
                    "selected_fields": selected_cols,
                    "view_type": "specific_detail"
                }
            ))

            # 4. 返回數據 (確保 EntityList 繼承了 BaseResponse)
            return EntityList(
                items=[EntityType.from_model(e) for e in entities if e],
                total_count=total_count,
                trace_id=trace_id # 顯式透傳 trace_id
            )
        except Exception as e:
            return ErrorMessage(
                message=f"Trna View Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )
