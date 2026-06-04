
import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.sce import SCEList, SCEResponse, SCEType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService


@strawberry.type
class AllSceQuery:
    @strawberry.field(name="all_sce")
    async def all_sce(
        self, 
        info: strawberry.Info, 
        page: Optional[PaginationInput] = None
    ) -> SCEResponse:
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            limit = page.limit if page else 100
            offset = page.offset if page else 0
            
            # 2. 执行业务逻辑
            entries, total_count, error = await DatasetService.get_all_sce_data(db, limit, offset)
            
            if error:
                return ErrorMessage(message=str(error), code="SCE_FETCH_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="sce_reference_browse",        # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(entries),
                request=request,                     # 自动带上 URL 和 Session
                metadata={                           # 业务元数据桶
                    "limit": limit,
                    "offset": offset,
                    "genome": "sce",                 # 标记为酵母参考基因组
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. 返回数据 (确保 SCEList 继承了 BaseResponse)
            return SCEList(
                items=[SCEType.from_model(e) for e in entries],
                total_count=total_count,
                has_more=(offset + len(entries)) < total_count,
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            return ErrorMessage(message=f"SCE Resolver Error: {str(e)}")



# 这个 Resolver 的重构逻辑与 HG38、MM39 完美对齐。通过在 metadata 中标记 genome: "sce"（酿酒酵母），你现在已经完成了人类、小鼠、酵母三大模式生物参考基因组查询的监控标准化。作为 IT 负责人，这种“模版化”的重构能让你的系统在面对不同实验需求时，具备极高的可预测性。
# 架构师笔记：为何这套“标准化”对 20 人团队很重要？自动化运维（Self-Healing）：如果你发现 sce_reference_browse 的 latency_ms 突增，而 hg38 正常，你可以瞬间判断出是 sce 相关的 MySQL 数据表索引出了问题，甚至能直接定位到是哪次大偏移量（offset）查询导致的。数据清洗（ELT）的福音：你的 DuckDB 同步脚本现在只需要识别 metadata->>'$.genome' 就能自动分库分表。这种**「配置即数据」**的设计，让你一个人就能维护极其庞大的生物信息学元数据库。为明日的 PostgreSQL 迁移扫平障碍：酵母基因组虽然比人类小，但其信号数组的密度可能更高。记录了现在的性能基准，明天迁移到 PostgreSQL 原生数组（REAL[]） 后，你可以用数据向那 20 位实验员证明你的 IT 架构升级是多么明智。