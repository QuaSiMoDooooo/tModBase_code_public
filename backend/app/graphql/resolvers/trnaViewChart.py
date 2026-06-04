

import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage
from app.graphql.types.entity import EntityType
from app.graphql.types.trnaViewChart import TrnaViewChartList, TrnaViewChartResult
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService


# app/graphql/resolvers/views.py

@strawberry.type
class TrnaViewChartQuery:

    @strawberry.field(name="trna_view_chart")
    async def trna_view_chart(
        self, 
        info: strawberry.Info, 
        name: str, 
        dataset: str
    ) -> TrnaViewChartResult:
        """獲取用於圖表展示的 tRNA 詳細視圖數據"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取請求上下文

            # 2. 執行業務邏輯 (通常涉及大量座標點或 JSON 數據解析)
            entities, total_count, error = await DatasetService.get_trna_view_chart_data(
                db, name=name, dataset=dataset
            )
            
            if error:
                return ErrorMessage(message=str(error), code="CHART_QUERY_ERROR")

            # 3. [核心重構]：規範化埋點
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            selected_cols = get_selected_columns(info)

            asyncio.create_task(TrackingService.push_query_log(
                event="trna_chart_view",             # 統一事件名
                trace_id=trace_id,                   # 鏈路追蹤
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=total_count,
                request=request,                     # 自動記錄 Session/URL
                metadata={                           # 業務元數據桶
                    "dataset": dataset,
                    "trna_name": name,
                    "viz_type": "line_chart_data",   # 標記為圖表數據類型
                    "selected_fields": selected_cols 
                }
            ))

            # 4. 返回數據 (確保 TrnaViewChartList 繼承了 BaseResponse)
            return TrnaViewChartList(
                items=[EntityType.from_model(e) for e in entities],
                total_count=total_count,
                trace_id=trace_id # 顯式透傳 trace_id
            )
        except Exception as e:
            return ErrorMessage(
                message=f"Chart Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )
