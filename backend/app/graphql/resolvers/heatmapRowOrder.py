import asyncio
import time

import strawberry

from app.graphql.types.base import ErrorMessage
from app.graphql.types.heatmapRow import HeatmapRowList, HeatmapRowResponse
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService


# app/graphql/resolvers/heatmap.py

@strawberry.type
class HeatmapRowOrderQuery:

    @strawberry.field(name="heatmap_row_order")
    async def heatmap_row_order(
        self, 
        info: strawberry.Info, 
        dataset: str, 
        base: str, 
        gap: str
    ) -> HeatmapRowResponse:
        """获取热图聚类后的行排序"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            # 2. 执行业务逻辑 (涉及层次聚类等复杂计算)
            ordered_names, count, error = await DatasetService.get_heatmap_row_order(
                db, dataset, base, gap
            )
            
            if error:
                return ErrorMessage(message=str(error), code="CLUSTER_CALC_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="heatmap_clustering",          # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=count,                    # 记录排序列数
                request=request,                     # 自动记录 Session/URL
                metadata={                           # 业务元数据桶
                    "dataset": dataset,
                    "base_type": base,
                    "gap_mode": gap,
                    "analysis_type": "hierarchical_clustering",
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. 返回结果 (确保 HeatmapRowList 继承了 BaseResponse)
            return HeatmapRowList(
                items=ordered_names, 
                total_count=count,
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            return ErrorMessage(message=f"Heatmap Clustering Error: {str(e)}", code="INTERNAL_ERROR")
