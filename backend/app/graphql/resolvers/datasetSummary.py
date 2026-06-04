

import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.dataset import DatasetEntryType
from app.graphql.types.datasetSummary import DatasetSummaryItem, DatasetSummaryList, DatasetSummaryResult
from app.graphql.utils import get_selected_columns, get_selected_fields
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService

@strawberry.type
class DatasetSummaryQuery:
      
    @strawberry.field
    async def dataset_summary(
        self, 
        info: strawberry.Info, 
        name: str  # 对应原 Flask 的 <name>
    ) -> DatasetSummaryResult:
        """获取数据集的元数据摘要信息"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request")
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
   

            # 调用新 Service
            entries, total_count, error = await DatasetService.get_dataset_summary_data(
                db, dataset_name=name
            )
            
            if error:
                return ErrorMessage(message=str(error), code="SUMMARY_QUERY_ERROR")

            asyncio.create_task(TrackingService.push_query_log(
                event="dataset_summary_query",
                trace_id=trace_id,  # 💡 傳入鏈路 ID
                latency_ms=round((time.time() - start_time) * 1000, 2),
                request=request,    # 💡 傳入 request 對齊數據
                metadata={"dataset": name, "result_count": total_count}
            ))

            # 3. 💡 重要修正：使用剛才定義的 DatasetSummaryItem.from_model
            return DatasetSummaryList(
                items=[DatasetSummaryItem.from_model(e) for e in entries],
                total_count=total_count,
                trace_id=trace_id 
            )
        except Exception as e:
            return ErrorMessage(message=f"Summary Resolver Error: {str(e)}")
        
   