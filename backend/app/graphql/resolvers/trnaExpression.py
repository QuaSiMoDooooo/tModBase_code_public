

import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.trnaExpression import TrnaExpressionList, TrnaExpressionResult, TrnaExpressionType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService

# app/graphql/resolvers/expression.py

@strawberry.type
class TrnaExpressionQuery:
     
    @strawberry.field(name="trna_expression")
    async def trna_expression(
        self, 
        info: strawberry.Info, 
        name: str, 
        page: Optional[PaginationInput] = None
    ) -> TrnaExpressionResult:
        """根据 tRNA 名称查询表达量数据 (支持前缀搜索)"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            limit = page.limit if page else 100
            offset = page.offset if page else 0

            # 2. 执行业务逻辑
            entities, total_count, error = await DatasetService.get_trna_expression_data(
                db, name=name, limit=limit, offset=offset
            )
            
            if error:
                return ErrorMessage(message=str(error), code="TRNA_QUERY_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="trna_expression_browse",      # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=total_count,
                request=request,                     # 自动记录 Session/URL
                metadata={                           # 业务参数桶
                    "search_term": name,             # 记录搜索关键词
                    "limit": limit,
                    "offset": offset,
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. 返回结果 (确保 TrnaExpressionList 继承了 BaseResponse)
            return TrnaExpressionList(
                items=[TrnaExpressionType.from_model(e) for e in entities],
                total_count=total_count,
                has_more=(offset + len(entities)) < total_count,
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            return ErrorMessage(
                message=f"TRNA Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )
