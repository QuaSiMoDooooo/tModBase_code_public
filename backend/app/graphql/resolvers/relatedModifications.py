

import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.relatedModification import RelatedModificationList, RelatedModificationResult, RelatedModificationType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService

# app/graphql/resolvers/modification.py

@strawberry.type
class RelatedModificationsQuery:
             
    @strawberry.field(name="related_modifications")
    async def related_modifications(
        self, 
        info: strawberry.Info, 
        name: str,  
        page: Optional[PaginationInput] = None
    ) -> RelatedModificationResult:
        """GraphQL 接口：根据酶名称查询其相关的修饰列表 (三表联合)"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文
            
            limit = page.limit if page else 100
            offset = page.offset if page else 0

            # 2. 调用业务逻辑 (三表联合查询)
            rows, total_count, error = await DatasetService.get_related_modification_data(
                db, 
                enz_name=name, 
                limit=limit, 
                offset=offset
            )
            
            if error:
                return ErrorMessage(message=str(error), code="JOIN_QUERY_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            selected_cols = get_selected_columns(info)

            asyncio.create_task(TrackingService.push_query_log(
                event="related_modification_query",   # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=total_count,
                request=request,                     # 自动记录 Session/URL/Trace
                metadata={                           # 业务元数据桶
                    "enz_name": name,                # 记录查询的酶名称
                    "limit": limit,
                    "offset": offset,
                    "query_strategy": "triple_join", # 标记查询策略，为明日优化留底
                    "selected_fields": selected_cols 
                }
            ))

            # 4. 转换并返回 (确保 RelatedModificationList 继承了 BaseResponse)
            items = [
                RelatedModificationType.from_joined_model(mod, mod_enz) 
                for mod, mod_enz in rows
            ]

            return RelatedModificationList(
                items=items,
                total_count=total_count,
                has_more=(offset + len(items)) < total_count,
                trace_id=trace_id # 显式透传 trace_id
            )

        except Exception as e:
            return ErrorMessage(
                message=f"RelatedMod Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )


# 这个 Resolver 的重构是你整个「酶-修饰-关联」三表联合查询（Modification JOIN ModificationEnzyme）标准化的大满贯收官。作为 IT 负责人，这种复杂的「多表关联」最考验系统的健壮性。通过规范化 metadata 桶，你可以在 DuckDB 中精准监控：“当查询某个‘明星酶’（如 TRMT61A）关联的几十个修饰时，三表 JOIN 的性能损耗到底是多少”。