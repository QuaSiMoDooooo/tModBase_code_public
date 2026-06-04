
import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.rmp import RMPList, RMPResult, RMPType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService



# app/graphql/resolvers/rmp.py

@strawberry.type
class RmpDataQuery:

    @strawberry.field(name="rmp_data")
    async def rmp_data(
        self, 
        info: strawberry.Info, 
        name: str, 
        page: Optional[PaginationInput] = None
    ) -> RMPResult:
        """根据基因符号查询 RMP 表达量数据"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            limit = page.limit if page else 100
            offset = page.offset if page else 0

            # 2. 执行业务逻辑
            entities, total_count, error = await DatasetService.get_rmp_data(
                db, symbol=name, limit=limit, offset=offset
            )
            
            if error:
                return ErrorMessage(message=str(error), code="RMP_QUERY_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="rmp_expression_query",        # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=total_count,
                request=request,                     # 自动记录 Session/URL/Trace
                metadata={                           # 业务元数据桶
                    "gene_symbol": name,             # 记录查询的基因符号
                    "limit": limit,
                    "offset": offset,
                    "data_source": "rmp_database",
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. [高阶修复]：使用海象运算符进行转换与空值过滤
            # 确保 items 完全符合 List[RMPType] 定义，不含 None
            items = [
                obj for e in entities 
                if (obj := RMPType.from_model(e)) is not None
            ]

            # 5. 返回结果 (确保 RMPList 继承了 BaseResponse)
            return RMPList(
                items=items,
                total_count=total_count,
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            return ErrorMessage(
                message=f"RMP Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )
