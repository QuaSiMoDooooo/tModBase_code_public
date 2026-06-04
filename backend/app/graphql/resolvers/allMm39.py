

import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.mm39 import MM39List, MM39Response, MM39Type
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService



@strawberry.type
class AllMM39Query:
    @strawberry.field(name="all_mm39")
    async def all_mm39(
        self, 
        info: strawberry.Info, 
        page: Optional[PaginationInput] = None
    ) -> MM39Response:
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            limit = page.limit if page else 100
            offset = page.offset if page else 0
            
            # 2. 执行业务逻辑
            entries, total_count, error = await DatasetService.get_all_mm39_data(db, limit, offset)
            
            if error:
                return ErrorMessage(message=str(error), code="MM39_FETCH_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="mm39_reference_browse",       # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(entries),
                request=request,                     # 自动记录 Session/URL
                metadata={                           # 业务参数桶
                    "limit": limit,
                    "offset": offset,
                    "genome": "mm39",                # 明确标记为小鼠参考基因组
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. 返回数据 (确保 MM39List 继承了 BaseResponse)
            return MM39List(
                items=[MM39Type.from_model(e) for e in entries],
                total_count=total_count,
                has_more=(offset + len(entries)) < total_count,
                trace_id=trace_id # 透传 ID
            )
        except Exception as e:
            return ErrorMessage(message=f"MM39 Resolver Error: {str(e)}")


# 这个 Resolver 的重构逻辑与 HG38 保持高度一致。通过在 metadata 中显式标记 genome: "mm39"，你可以在 DuckDB 中实现跨物种的性能横向对比（比如对比小鼠和人类参考基因组的查询耗时差异）。作为 IT 负责人，这种标准化是自动化运维的基础。