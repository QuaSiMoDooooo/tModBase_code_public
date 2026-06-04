

import asyncio
import time

import strawberry

from app.graphql.types.base import ErrorMessage
from app.graphql.types.tissue import TissuePoint, TissueResponse, TissueResultList
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService


# app/graphql/resolvers/analysis.py

@strawberry.type
class TissueAnalysisQuery:
        
    @strawberry.field(name="tissue_analysis")
    async def tissue_analysis(
        self, 
        info: strawberry.Info, 
        datasets: str, 
        name: str, 
        base: str
    ) -> TissueResponse:
        """跨数据集组织修饰比例分析接口"""
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            # 2. 调用业务逻辑
            raw_data, count, error = await DatasetService.get_tissue_analysis_data(
                db, datasets, name, base
            )
            
            if error:
                return ErrorMessage(message=str(error), code="TISSUE_QUERY_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="tissue_comparison_query",     # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=count,                    # 记录数据点数
                request=request,                     # 自动记录 Session/URL
                metadata={                           # 业务元数据桶
                    "datasets_queried": datasets,    # 记录涉及的数据集字符串
                    "trna_name": name,
                    "base_type": base,
                    "analysis_type": "cross_tissue_comparison",
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. 返回结果 (确保 TissueResultList 继承了 BaseResponse)
            return TissueResultList(
                items=[TissuePoint(dataset_info=p[0], pos_index=p[1], value=p[2]) for p in raw_data],
                total_count=count,
                trace_id=trace_id # 显式透传 trace_id 给前端
            )
        except Exception as e:
            return ErrorMessage(
                message=f"Tissue Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )
