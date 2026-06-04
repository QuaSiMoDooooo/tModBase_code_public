
import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.modomics import ModomicsType
from app.graphql.types.modomicsSpecies import ModomicsSpeciesList, ModomicsSpeciesResult
from app.graphql.utils import get_selected_columns, get_selected_fields
from app.models.modomics import Modomics
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService


# app/graphql/resolvers/modomics.py

@strawberry.type
class ModomicsSpeciesQuery:
    @strawberry.field
    async def modomics_species(
        self, 
        info: strawberry.Info,
        species: str,
        page: Optional[PaginationInput] = None
    ) -> ModomicsSpeciesResult:
        """根据物种查询修饰列表"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            limit = page.limit if page else 100
            offset = page.offset if page else 0

            # 2. 字段选择 (ORM 级别优化：仅加载前端勾选的字段)
            load_opts = get_selected_fields(Modomics, info)
            
            # 3. 执行业务逻辑
            entities, total_count, error = await DatasetService.get_modomics_species_data(
                db, 
                species=species, 
                limit=limit, 
                offset=offset, 
                modomics_load_options=load_opts
            )
            
            if error:
                return ErrorMessage(message=str(error), code="SPECIES_QUERY_ERROR")

            # 4. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            selected_cols = get_selected_columns(info)

            asyncio.create_task(TrackingService.push_query_log(
                event="modomics_species_search",     # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(entities or []),
                request=request,                     # 自动记录 Session/URL
                metadata={                           # 业务元数据桶
                    "species": species,              # 记录查询的物种
                    "limit": limit,
                    "offset": offset,
                    "selected_fields": selected_cols,
                    "query_strategy": "load_options"  # 标记是否使用了按需加载策略
                }
            ))

            # 5. 返回结果 (确保 ModomicsSpeciesList 继承了 BaseResponse)
            return ModomicsSpeciesList(
                items=[ModomicsType.from_model(e) for e in (entities or [])],
                total_count=total_count,
                has_more=(offset + len(entities or [])) < total_count,
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            return ErrorMessage(message=f"Modomics Species Resolver Error: {str(e)}", code="INTERNAL_ERROR")
