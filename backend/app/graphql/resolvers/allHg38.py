import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.hg38 import HG38List, HG38Result, HG38Type
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService


@strawberry.type
class AllHG38Query:
    @strawberry.field(name="all_hg38")
    async def all_hg38(
        self, 
        info: strawberry.Info, 
        page: Optional[PaginationInput] = None
    ) -> HG38Result:
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            limit = page.limit if page else 100
            offset = page.offset if page else 0
            
            # 2. 执行业务逻辑
            entries, total_count, error = await DatasetService.get_all_hg38_data(db, limit, offset)
            
            if error:
                return ErrorMessage(message=str(error), code="HG38_FETCH_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="hg38_browse",                 # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(entries),
                request=request,                     # 自动记录 Session/URL/Trace
                metadata={                           # 业务参数桶
                    "limit": limit,
                    "offset": offset,
                    "genome": "hg38",                # 明确标记为人类参考基因组
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. 返回数据 (确保 HG38List 继承了 BaseResponse)
            return HG38List(
                items=[HG38Type.from_model(e) for e in entries],
                total_count=total_count,
                has_more=(offset + len(entries)) < total_count,
                trace_id=trace_id # 透传 ID
            )
        except Exception as e:
            return ErrorMessage(message=f"HG38 Resolver Error: {str(e)}")


# 这个 Resolver 的重构重点在于：作为**参考基因组（Reference Genome）**的大数据量查询，记录 limit/offset 对于分析用户的浏览习惯至关重要。同时，这也是我们明天引入 **PostgreSQL 迁移（从 MySQL 搬运 JSON 数组到 pg 原生数组）**的主要目标之一
# 架构师笔记：为何要特别标记 genome: "hg38"？多表聚合分析：你后面还有 mm39 (小鼠) 和 sce (酵母) 的接口。如果不在 metadata 里标记，你以后在 DuckDB 里想看“哪个物种的参考序列被查得最勤”，你得去解析 event 字符串。现在直接查询 metadata->>'$.genome' 即可，速度极快。性能瓶颈定位：参考基因组数据通常很大。通过记录 limit/offset 和 latency_ms，你可以精准发现：“当 offset 超过 1 万时，MySQL 的查询是否出现了明显的慢查询？”这为你明天的 PostgreSQL 迁移优化（如：如何优化大偏移量查询）提供了数据支撑。前端联动：通过 trace_id 的透传，如果前端显示数据报错，你拿这个 ID 进后端日志一搜，就能立刻定位是数据库超时还是 Pydantic 校验失败。