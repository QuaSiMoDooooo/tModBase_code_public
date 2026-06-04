
import asyncio
import time
from typing import Optional

import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.snp import SNPList, SNPResponse, SNPType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService


@strawberry.type
class AllSnpsQuery:
    @strawberry.field(name="all_snps")
    async def all_snps(
        self, 
        info: strawberry.Info, 
        page: Optional[PaginationInput] = None
    ) -> SNPResponse:
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            limit = page.limit if page else 100
            offset = page.offset if page else 0
            
            # 2. 调用业务逻辑
            entries, total_count, error = await DatasetService.get_all_snp_data(db, limit, offset)
            
            if error:
                return ErrorMessage(message=str(error), code="SNP_FETCH_ERROR")

            # 3. [核心重构]：规范化埋点
            # 提取 TraceID
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="snp_data_browse",             # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(entries),
                request=request,                     # 自动记录 Session/URL
                metadata={                           # 业务元数据“桶”
                    "limit": limit,
                    "offset": offset,
                    "data_type": "genomic_variants", # 标记数据类型
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. 返回数据 (确保 SNPList 继承了 BaseResponse)
            return SNPList(
                items=[SNPType.from_model(e) for e in entries],
                total_count=total_count,
                has_more=(offset + len(entries)) < total_count,
                trace_id=trace_id # 显式传递给 BaseResponse
            )
        except Exception as e:
            return ErrorMessage(message=f"SNP Resolver Error: {str(e)}")


# 架构师笔记：为何即便字段类似也要坚持标准化？数据分析的“无偏差”：在 DuckDB 中，如果所有 browse 事件的 metadata 结构一致，你的 AI 训练脚本可以统一使用一套特征提取逻辑。性能基准对比：SNP 数据的量级通常远大于疾病或酶数据。通过横向对比不同 Resolver 的 latency_ms，你可以精准发现：“为什么同样是翻页 100 条，SNP 接口比 Disease 接口慢 5 倍？”未来的 PostgreSQL 优化：针对 SNP 这类稀疏数据，你在迁移到 PostgreSQL 后可能会尝试 布隆过滤器 (Bloom Filter) 或 BRIN 索引。现在的埋点数据将成为你证明“优化有效”的最有力证据。