import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.relatedPublication import RelatedPublicationList, RelatedPublicationResult, RelatedPublicationType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService


# app/graphql/resolvers/publication.py

@strawberry.type
class RelatedPublicationsQuery:

    @strawberry.field(name="related_publications")
    async def related_publications(
        self, 
        info: strawberry.Info, 
        name: str,  # 这里的 name 对应酶的名称 (enz_name)
        page: Optional[PaginationInput] = None
    ) -> RelatedPublicationResult:
        """GraphQL 接口：获取与特定酶相关的文献详情 (三表 JOIN)"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文
            
            # 1. 分页参数处理 (默认 limit 设为 10，保护内存)
            limit = page.limit if page else 10
            offset = page.offset if page else 0

            # 2. 调用业务逻辑 (三表联合查询)
            rows, total_count, error = await DatasetService.get_related_publication_data(
                db, 
                enz_name=name, 
                limit=limit, 
                offset=offset
            )
            
            if error:
                return ErrorMessage(message=str(error), code="PUB_JOIN_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            selected_cols = get_selected_columns(info)

            asyncio.create_task(TrackingService.push_query_log(
                event="related_publication_query",    # 统一事件名
                trace_id=trace_id,                    # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=total_count,
                request=request,                      # 自动记录 Session/URL/Trace
                metadata={                            # 业务元数据桶
                    "enz_name": name,                 # 记录查询的酶名称
                    "limit": limit,
                    "offset": offset,
                    "query_strategy": "triple_join",  # 标记查询策略，为明日优化留底
                    "selected_fields": selected_cols 
                }
            ))

            # 4. 封装返回数据 (确保 RelatedPublicationList 继承了 BaseResponse)
            items = [
                RelatedPublicationType.from_joined_model(pub_obj, rel_obj) 
                for pub_obj, rel_obj in rows
            ]

            return RelatedPublicationList(
                items=items,
                total_count=total_count,
                has_more=(offset + len(items)) < total_count,
                trace_id=trace_id # 显式透传 trace_id
            )

        except Exception as e:
            return ErrorMessage(
                message=f"Publication Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )
