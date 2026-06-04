


import asyncio
import time

import strawberry

from app.graphql.types.base import ErrorMessage
from app.graphql.types.dataset import AllDatasetEntriesResult, DatasetEntryList, DatasetEntryType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService

# app/graphql/resolvers/dataset.py

@strawberry.type
class DatasetQuery:
    @strawberry.field
    async def all_dataset_entries(
        self, 
        info: strawberry.Info
    ) -> AllDatasetEntriesResult:
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            # 1. 获取数据 (底层可能走 Redis 缓存，这是你之前优化的成果)
            entries = await DatasetService.get_all_dataset_entries(db)
            
            # 2. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            selected_cols = get_selected_columns(info)

            asyncio.create_task(TrackingService.push_query_log(
                event="dataset_list_browse",         # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(entries),
                request=request,                     # 自动记录 Session/URL
                metadata={                           # 业务元数据桶
                    "query_type": "all_entries",
                    "selected_fields": selected_cols, # 记录前端关注的列
                    "source": "cache_or_db"          # 标记数据来源
                }
            ))

            # 3. 返回数据 (确保 DatasetEntryList 继承了 BaseResponse)
            return DatasetEntryList(
                items=[DatasetEntryType.from_model(e) for e in entries],
                total_count=len(entries),
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            # 统一错误处理，确保前端不会因为 Resolver 崩溃而白屏
            return ErrorMessage(
                message=f"Dataset Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )
