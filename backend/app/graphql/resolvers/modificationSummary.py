


import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage
from app.graphql.types.modificationEntry import ModificationEntryType, ModificationList, ModificationResponse
from app.graphql.types.modificationSummary import ModificationSummaryList, ModificationSummaryResult
from app.graphql.utils import get_selected_columns, get_selected_fields
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService

# app/graphql/resolvers/modification.py

@strawberry.type
class ModificationSummaryQuery:
             
    @strawberry.field(name="modification_summary") 
    async def modification_summary(
        self, 
        info: strawberry.Info, 
        name: str  
    ) -> ModificationSummaryResult:
        """根据修饰名称获取详细摘要信息"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            # 2. 调用业务逻辑
            entries, total_count, error = await DatasetService.get_modification_summary_data(
                db, mod_name=name
            )
            
            if error:
                return ErrorMessage(message=str(error), code="MOD_SUMMARY_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            selected_cols = get_selected_columns(info)

            asyncio.create_task(TrackingService.push_query_log(
                event="modification_summary_query",  # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=total_count,
                request=request,                     # 自动记录 Session/URL
                metadata={                           # 业务元数据桶
                    "mod_name": name,                # 记录查询的修饰名
                    "query_type": "entity_summary",  # 标记查询类型
                    "selected_fields": selected_cols # 记录前端关注的列
                }
            ))

            # 4. 返回数据 (确保 ModificationSummaryList 继承了 BaseResponse)
            return ModificationSummaryList(
                items=[ModificationEntryType.from_model(e) for e in entries],
                total_count=total_count,
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            return ErrorMessage(
                message=f"Modification Summary Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )
