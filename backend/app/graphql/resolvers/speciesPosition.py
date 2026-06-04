import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.position import PositionList, PositionResult, PositionType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService

# app/graphql/resolvers/position.py

@strawberry.type
class SpeciesPositionQuery:

    @strawberry.field(name="species_position")
    async def species_position(
        self, 
        info: strawberry.Info, 
        species: str, 
        page: Optional[PaginationInput] = None
    ) -> PositionResult:
        """根据物种查询位置分布数据 (包含复杂文本过滤)"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            limit = page.limit if page else 100
            offset = page.offset if page else 0

            # 2. 执行业务逻辑
            entities, total_count, error = await DatasetService.get_species_position_data(
                db, species=species, limit=limit, offset=offset
            )
            
            if error:
                return ErrorMessage(message=str(error), code="POSITION_QUERY_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="species_position_browse",     # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=total_count,
                request=request,                     # 自动记录 Session/URL
                metadata={                           # 业务元数据桶
                    "species": species,              # 记录查询的物种
                    "limit": limit,
                    "offset": offset,
                    "analysis_type": "genomic_position",
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. 返回结果 (确保 PositionList 继承了 BaseResponse)
            return PositionList(
                items=[PositionType.from_model(e) for e in entities],
                total_count=total_count,
                has_more=(offset + len(entities)) < total_count,
                trace_id=trace_id # 显式透传 trace_id 给前端
            )
        except Exception as e:
            return ErrorMessage(
                message=f"Position Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )
