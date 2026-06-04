
import asyncio
import time

import strawberry

from app.graphql.types.base import ErrorMessage
from app.graphql.types.enzyme import EnzymeType
from app.graphql.types.enzymeSummary import EnzymeSummaryList, EnzymeSummaryResult
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService


# app/graphql/resolvers/enzyme.py

@strawberry.type
class EnzymeSummaryQuery:
    
    @strawberry.field(name="enzyme_summary")
    async def enzyme_summary(
        self, 
        info: strawberry.Info, 
        name: str  
    ) -> EnzymeSummaryResult:
        """根据酶简称获取详细摘要信息"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            # 2. 调用业务逻辑
            entries, total_count, error = await DatasetService.get_enzyme_summary_data(
                db, enz_name=name
            )
            
            if error:
                return ErrorMessage(message=str(error), code="ENZYME_SUMMARY_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="enzyme_summary_query",        # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=total_count,
                request=request,                     # 自动记录 Session/URL/Trace
                metadata={                           # 业务元数据桶
                    "enz_name": name,                # 记录查询的酶名称
                    "query_type": "entity_summary",  # 标记查询类型
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. 返回数据 (确保 EnzymeSummaryList 继承了 BaseResponse)
            return EnzymeSummaryList(
                items=[EnzymeType.from_model(e) for e in entries],
                total_count=total_count,
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            return ErrorMessage(
                message=f"Enzyme Summary Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )


# 这个 Resolver 的重构重点在于：作为一个特定实体（酶）的摘要查询，它是典型的“搜索/详情”类接口。通过将 enz_name 收纳进 metadata 桶，你可以监控用户最感兴趣的酶是什么，并以此为依据在 PostgreSQL 中建立针对性的 B-Tree 索引。作为 IT 负责人，这种规范化让你的 DuckDB 监控可以轻松回答：“过去 24 小时内，哪种酶被查询的频率最高？