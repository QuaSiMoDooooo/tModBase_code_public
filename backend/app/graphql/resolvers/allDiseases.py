


import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.disease import DiseaseList, DiseaseResponse, DiseaseType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService


@strawberry.type
class AllDiseasesQuery:
    @strawberry.field(name="all_diseases")
    async def all_diseases(
        self, 
        info: strawberry.Info, 
        page: Optional[PaginationInput] = None
    ) -> DiseaseResponse:
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 获取请求对象
            
            limit = page.limit if page else 100
            offset = page.offset if page else 0
            
            # 2. 调用业务逻辑
            entries, total_count, error = await DatasetService.get_all_disease_data(db, limit, offset)
            
            if error:
                return ErrorMessage(message=str(error), code="DISEASE_FETCH_ERROR")

            # 3. [核心重构]：规范化埋点
            # 提取 TraceID
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="disease_data_browse",        # 统一事件名
                trace_id=trace_id,                  # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(entries),            # 结果计数
                request=request,                    # 自动带上 URL 和 Session
                metadata={                          # 业务元数据“桶”
                    "limit": limit,
                    "offset": offset,
                    "page_mode": "pagination",
                    # 进阶：如果前端勾选了字段，也可以记录
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. 返回数据 (DiseaseList 继承自 BaseResponse，自动带上 trace_id)
            return DiseaseList(
                items=[DiseaseType.from_model(e) for e in entries],
                total_count=total_count,
                has_more=(offset + len(entries)) < total_count,
                trace_id=trace_id # 显式传递给 BaseResponse
            )
        except Exception as e:
            return ErrorMessage(message=f"Disease Resolver Error: {str(e)}")


# 💡 架构师笔记：为什么这个 metadata 桶很重要？数据洁癖：你之前的 push_query_log 传的是个“大杂烩”字典。现在主干字段（event, latency）是强类型的，业务字段（limit, offset）是动态的。这在 DuckDB 里查询时效率极高。AI 预训练：当你以后把这些日志喂给 AI，它会学习到：“当 event 是 disease_data_browse 时，metadata 里的 limit 代表了用户的阅读深度。”零破坏升级：如果你明天想在这个接口加一个 disease_category 筛选，你只需要在 metadata 里加个 key，不需要改 TrackingService 的入参，也不需要改数据库表结构。