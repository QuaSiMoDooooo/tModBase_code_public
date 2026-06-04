
import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.modomics import ModomicsNameList, ModomicsNameResult, ModomicsType
from app.graphql.utils import get_selected_columns, get_selected_fields
from app.models.modomics import Modomics
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService

# app/graphql/resolvers/modomics.py

@strawberry.type
class ModomicsNameQuery:
    @strawberry.field
    async def modomics_name(
        self, 
        info: strawberry.Info, 
        name: str,
        page: Optional[PaginationInput] = None
    ) -> ModomicsNameResult:
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            limit = page.limit if page else 100
            offset = page.offset if page else 0

            # 2. 字段选择 (ORM 级别优化：仅加载前端勾选的字段)
            load_opts = get_selected_fields(Modomics, info)
            
            # 3. 执行业务逻辑
            entities, total_count, error = await DatasetService.get_modomics_name_data(
                db, 
                name=name, 
                limit=limit, 
                offset=offset, 
                modomics_load_options=load_opts
            )
            
            if error:
                return ErrorMessage(message=str(error), code="SERVICE_ERROR")

            # 4. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            selected_cols = get_selected_columns(info)

            asyncio.create_task(TrackingService.push_query_log(
                event="modomics_name_search",         # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(entities or []),
                request=request,                     # 自动记录 Session/URL
                metadata={                           # 业务元数据桶
                    "search_term": name,             # 记录原始搜索词
                    "limit": limit,
                    "offset": offset,
                    "selected_fields": selected_cols,
                    "species": "N/A"                 # 保持与原有埋点兼容
                }
            ))

            # 5. 返回结果 (确保 ModomicsNameList 继承了 BaseResponse)
            return ModomicsNameList(
                items=[ModomicsType.from_model(e) for e in (entities or [])],
                total_count=total_count,
                has_more=(offset + len(entities or [])) < total_count,
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            return ErrorMessage(message=f"ModomicsName Error: {str(e)}", code="INTERNAL_ERROR")
