import asyncio
import time

import strawberry

from app.graphql.types.base import ErrorMessage
from app.graphql.types.enzyme import EnzymeList, EnzymeResponse, EnzymeType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService


@strawberry.type
class AllEnzymesQuery:
    @strawberry.field(name="all_enzymes")
    async def all_enzymes(self, info: strawberry.Info) -> EnzymeResponse:
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            # 1. 执行业务逻辑
            entries, error = await DatasetService.get_all_enzymes_data(db)
            
            if error:
                return ErrorMessage(message=str(error), code="ENZYME_FETCH_ERROR")

            # 2. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="enzyme_dictionary_browse",     # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(entries),
                request=request,                     # 自动记录 Session/URL
                metadata={                           # 业务元数据收纳桶
                    "query_type": "full_list",       # 标记为全量查询
                    "selected_fields": get_selected_columns(info) # 记录前端关注的字段
                }
            ))

            # 3. 返回数据 (确保 EnzymeList 继承了 BaseResponse)
            return EnzymeList(
                items=[EnzymeType.from_model(e) for e in entries],
                total_count=len(entries),
                trace_id=trace_id # 显式透传 trace_id 给前端
            )
        except Exception as e:
            return ErrorMessage(message=f"Enzyme Resolver Error: {str(e)}")

# 这个 Resolver 的重构重点在于：作为一个“字典类（Dictionary）”接口，虽然参数较少，但它是系统中的高频基础查询。通过规范化 metadata，你可以监控用户对“酶数据库”的全量访问频率，并确保 TraceID 完整贯穿。作为 IT 负责人，这种规范化能让你在 DuckDB 中一眼看出：“哪些用户（SessionID）在查询酶字典后，紧接着进行了位点分析（Position Analysis）”。