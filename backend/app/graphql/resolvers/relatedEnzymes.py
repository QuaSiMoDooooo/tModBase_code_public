

import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.relatedEnzyme import RelatedEnzymeList, RelatedEnzymeResult, RelatedEnzymeType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService

# app/graphql/resolvers/enzyme.py

@strawberry.type
class RelatedEnzymesQuery:
    
    @strawberry.field(name="related_enzymes")
    async def related_enzymes(
        self, 
        info: strawberry.Info, 
        name: str, 
        page: Optional[PaginationInput] = None
    ) -> RelatedEnzymeResult:
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            limit = page.limit if page else 100
            offset = page.offset if page else 0

            # 2. 执行业务逻辑 (涉及多表关联 JOIN)
            rows, total_count, error = await DatasetService.get_related_enzyme_data(
                db, mod_name=name, limit=limit, offset=offset
            )
            
            if error:
                return ErrorMessage(message=str(error), code="JOIN_QUERY_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="related_enzyme_query",         # 统一事件名
                trace_id=trace_id,                    # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=total_count,
                request=request,                      # 自动记录 Session/URL
                metadata={                            # 业务元数据桶
                    "mod_name": name,                 # 记录查询的修饰名
                    "limit": limit,
                    "offset": offset,
                    "query_strategy": "join_query",   # 标记查询策略，方便明天对比性能
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. 转换并返回 (确保 RelatedEnzymeList 继承了 BaseResponse)
            return RelatedEnzymeList(
                items=[RelatedEnzymeType.from_joined_model(r[0], r[1]) for r in rows],
                total_count=total_count,
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            return ErrorMessage(
                message=f"Related Enzyme Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )
