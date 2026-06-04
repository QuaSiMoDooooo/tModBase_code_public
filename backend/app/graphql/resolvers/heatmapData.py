import asyncio
import time

import strawberry

from app.graphql.types.base import ErrorMessage
from app.graphql.types.heatmapPoint import HeatmapDataList, HeatmapDataResponse, HeatmapPoint
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService


# app/graphql/resolvers/heatmap.py

@strawberry.type
class HeatmapDataQuery:

    @strawberry.field(name="heatmap_data")
    async def heatmap_data(
        self, 
        info: strawberry.Info, 
        dataset: str, 
        base: str, 
        gap: str
    ) -> HeatmapDataResponse:
        """获取热图全量点位数据"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            # 2. 执行业务逻辑 (涉及大量点位聚合)
            raw_data, count, error = await DatasetService.get_heatmap_data(
                db, dataset, base, gap
            )
            
            if error:
                return ErrorMessage(message=str(error), code="HEATMAP_DATA_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="heatmap_data_query",          # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=count,                    # 记录热图点位数
                request=request,                     # 自动带上 URL 和 Session
                metadata={                           # 业务元数据桶
                    "dataset": dataset,
                    "base_type": base,
                    "gap_mode": gap,
                    "viz_type": "heatmap",           # 标记可视化类型
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. 返回格式转换 (确保 HeatmapDataList 继承了 BaseResponse)
            return HeatmapDataList(
                items=[HeatmapPoint(pos_index=p[0], name=p[1], value=p[2]) for p in raw_data],
                total_count=count,
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            return ErrorMessage(message=f"Heatmap Resolver Error: {str(e)}", code="INTERNAL_ERROR")
