

import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage
from app.graphql.types.modificationEntry import ModificationEntryType, ModificationList, ModificationResponse
from app.graphql.utils import get_selected_columns, get_selected_fields
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService
# app/graphql/resolvers/modification.py

@strawberry.type
class ModificationEntryQuery:
   
    @strawberry.field
    async def modification_entry(
        self,
        info: strawberry.Info
    ) -> ModificationResponse:
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文
            
            # 2. 调用业务逻辑
            entries, error = await DatasetService.get_modification_entry_data(db)
            
            if error:
                return ErrorMessage(message=str(error), code="MOD_FETCH_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            selected_cols = get_selected_columns(info)

            asyncio.create_task(TrackingService.push_query_log(
                event="modification_dictionary_browse", # 统一事件名
                trace_id=trace_id,                      # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(entries),
                request=request,                        # 自动记录 Session/URL
                metadata={                              # 业务元数据桶
                    "query_type": "full_dictionary",
                    "selected_fields": selected_cols,   # 记录前端关注的修饰字段
                    "total_entries": len(entries)
                }
            ))

            # 4. 返回数据 (确保 ModificationList 继承了 BaseResponse)
            return ModificationList(
                items=[ModificationEntryType.from_model(e) for e in entries],
                total_count=len(entries),
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            return ErrorMessage(
                message=f"Modification Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )
