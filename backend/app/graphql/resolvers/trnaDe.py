
import asyncio
import time
from typing import Optional, cast

import strawberry
from strawberry.scalars import JSON

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.trnaDe import TrnaDEList, TrnaDEResponse, TrnaDEType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService


# app/graphql/resolvers/trna_de.py

@strawberry.type
class TrnaDeQuery:

    @strawberry.field(name="trna_de_query")
    async def trna_de_query(
        self, 
        info: strawberry.Info, 
        project: str, 
        page: Optional[PaginationInput] = None
    ) -> TrnaDEResponse:
        """根据项目名称查询 tRNA 差异表达数据"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            limit = page.limit if page else 100
            offset = page.offset if page else 0

            # 2. 执行业务逻辑
            entities, total_count, error = await DatasetService.get_trna_de_data(
                db, project=project, limit=limit, offset=offset
            )
            
            if error:
                return ErrorMessage(message=str(error), code="TRNA_DE_QUERY_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="trna_diff_expression_query",  # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=total_count,
                request=request,                     # 自动记录 Session/URL
                metadata={                           # 业务元数据桶
                    "project": project,              # 记录查询的项目名
                    "limit": limit,
                    "offset": offset,
                    "analysis_type": "differential_expression",
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. [高阶修复]：使用海象运算符过滤并安全转换
            items = [obj for e in entities if (obj := TrnaDEType.from_model(e)) is not None]

            # 5. 返回结果 (确保 TrnaDEList 继承了 BaseResponse)
            return TrnaDEList(
                items=items, 
                total_count=total_count,
                trace_id=trace_id # 显式透传 trace_id 给前端
            )
        except Exception as e:
            return ErrorMessage(
                message=f"TrnaDE Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )
