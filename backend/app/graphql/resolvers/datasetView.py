import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.entity import DatasetEntityResult, EntityList, EntityType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService

# app/graphql/resolvers/views.py

@strawberry.type
class DatasetViewQuery:
    @strawberry.field(name="all_dataset_views")
    async def all_dataset_views(
        self, 
        info: strawberry.Info, 
        page: Optional[PaginationInput] = None
    ) -> DatasetEntityResult: 
        """GraphQL 接口：分页浏览所有数据集实体视图"""
        try:
            print("1111")
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文
            
            limit = page.limit if page else 100
            offset = page.offset if page else 0

            # 2. 执行业务逻辑
            entities, total_count, error = await DatasetService.get_all_dataset_views_data(
                db, limit=limit, offset=offset
            )
            
            if error:
                return ErrorMessage(message=str(error), code="FETCH_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="all_views_browse",            # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(entities),            # 本次获取的数据量
                request=request,                     # 自动记录 Session/URL/Trace
                metadata={                           # 业务参数桶
                    "limit": limit,
                    "offset": offset,
                    "view_type": "entity_view",      # 标记视图类型
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. 返回数据 (确保 EntityList 继承了 BaseResponse)
            return EntityList(
                items=[EntityType.from_model(e) for e in entities if e],
                total_count=total_count,
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            return ErrorMessage(message=f"DatasetView Resolver Error: {str(e)}", code="INTERNAL_ERROR")
