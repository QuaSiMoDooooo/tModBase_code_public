import asyncio
import time

import strawberry

from app.core.constants import get_species_by_dataset
from app.graphql.types.base import ErrorMessage
from app.graphql.types.entity import DatasetEntityResult, EntityList, EntityType
from app.graphql.utils import get_selected_columns, get_selected_fields
from app.models.modomics import Modomics
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService

# app/graphql/resolvers/entities.py

@strawberry.type
class DatasetEntitiesQuery:
    
    @strawberry.field
    async def dataset_entities(
        self, 
        info: strawberry.Info, 
        dataset: str,
    ) -> DatasetEntityResult:
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            # 2. 字段选择和 Load Options (保持原有的按需加载逻辑)
            selected_cols = get_selected_columns(info)
            # 这里的 get_selected_fields 是你之前优化的性能利器，继续保留
            load_opts = get_selected_fields(Modomics, info, required_fields=["name", "modified_sequence"])
            
            # 3. 调用 Service (内部已含 Redis 逻辑)
            entities, error = await DatasetService.get_dataset_view_data(
                db, dataset, modomics_load_options=load_opts
            )
            
            if error or entities is None:
                return ErrorMessage(message=str(error or "No data found"), code="NOT_FOUND")
            
            # 4. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            species = get_species_by_dataset(dataset) or "Unknown"

            asyncio.create_task(TrackingService.push_query_log(
                event="dataset_entities_query",      # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(entities),
                request=request,                     # 自动记录 Session/URL
                metadata={                           # 业务元数据桶
                    "dataset": dataset,
                    "species": species,
                    "selected_fields": selected_cols,
                    "cache_hit": "unknown",          # 未来可以在 Service 层返回此状态
                    "load_strategy": "joinedload" if load_opts else "lazy"
                }
            ))

            # 5. 返回数据 (确保 EntityList 继承了 BaseResponse)
            return EntityList(
                items=[EntityType.from_model(e) for e in entities],
                total_count=len(entities),
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            return ErrorMessage(message=f"Entities Resolver Error: {str(e)}", code="INTERNAL_ERROR")
