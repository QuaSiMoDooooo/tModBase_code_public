



import asyncio
import time

import strawberry

from app.graphql.types.base import ErrorMessage
from app.graphql.types.hg38 import HG38Type
from app.graphql.types.mm39 import MM39Type
from app.graphql.types.sce import SCEType
from app.graphql.types.trnaEntry import TrnaEntryList, TrnaEntryResponse
from app.graphql.utils import get_selected_columns
from app.models.hg38 import HG38
from app.models.mm39 import MM39
from app.models.sce import SCE
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService



# app/graphql/resolvers/reference.py

@strawberry.type
class TrnaEntryQuery:

    @strawberry.field(name="trna_entry")
    async def trna_entry(
        self, 
        info: strawberry.Info, 
        species: str, 
        name: str
    ) -> TrnaEntryResponse:
        """根据物种和名称跨表获取参考序列条目"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            # 2. 调用 Service：获取数据及所使用的模型类
            entities, count, model_class, error = await DatasetService.get_trna_entry_data(
                db, species, name
            )
            
            if error:
                return ErrorMessage(message=str(error), code="ENTRY_QUERY_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="trna_entry_lookup",           # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=count,
                request=request,                     # 自动记录 Session/URL
                metadata={                           # 业务元数据桶
                    "species": species,
                    "trna_name": name,
                    "target_table": model_class.__tablename__ if model_class else "unknown",
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. 动态转换逻辑 (保持原有灵活性)
            # 引入模型类用于判断
            from app.models.hg38 import HG38
            from app.models.mm39 import MM39
            from app.models.sce import SCE

            items = []
            for e in entities:
                if isinstance(e, HG38):
                    items.append(HG38Type.from_model(e))
                elif isinstance(e, MM39):
                    items.append(MM39Type.from_model(e))
                elif isinstance(e, SCE):
                    items.append(SCEType.from_model(e))

            # 5. 返回结果 (确保 TrnaEntryList 继承了 BaseResponse)
            return TrnaEntryList(
                items=items, 
                total_count=count,
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            return ErrorMessage(
                message=f"Trna Entry Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )
