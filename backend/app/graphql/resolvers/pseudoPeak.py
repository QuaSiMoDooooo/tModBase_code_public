


import asyncio
import time

import strawberry

from app.graphql.types.base import ErrorMessage
from app.graphql.types.pseudoPeak import PseudoPeakList, PseudoPeakResponse, PseudoPeakType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService


# app/graphql/resolvers/analysis.py

@strawberry.type
class PseudoPeakQuery:
     
    @strawberry.field(name="pseudo_peak_query")
    async def pseudo_peak_query(
        self, 
        info: strawberry.Info, 
        name: str
    ) -> PseudoPeakResponse: 
        """
        重构原 Flask: /get-pseudo-peak/<name>
        计算指定 tRNA 的伪峰（Pseudo Peak）信号分布
        """
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 提取请求上下文

            # 2. 调用 Service 层（内部执行 NumPy 向量化计算）
            data_dict, error_msg = await DatasetService.get_pseudo_peak_data(db, name)
            
            if error_msg or data_dict is None:
                return ErrorMessage(message=str(error_msg or "Unknown Error"), code="CALC_ERROR")

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="pseudo_peak_analysis",        # 统一事件名
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=1,                        # 单次分析返回 1 组结果
                request=request,                     # 自动记录 Session/URL/Trace
                metadata={                           # 业务元数据桶
                    "trna_name": name,               # 记录查询的序列名
                    "peak_length": len(data_dict["peak"]),
                    "analysis_mode": "numpy_vectorized",
                    "selected_fields": get_selected_columns(info) 
                }
            ))

            # 4. 返回结果 (确保 PseudoPeakList 继承了 BaseResponse)
            peak_detail = PseudoPeakType(
                peak=data_dict["peak"],
                ws=data_dict["ws"],
                ratio=data_dict["ratio"]
            )

            return PseudoPeakList(
                items=peak_detail,
                total_count=1,
                trace_id=trace_id # 显式透传 trace_id
            )

        except Exception as e:
            return ErrorMessage(
                message=f"PseudoPeak Resolver Error: {str(e)}",
                code="INTERNAL_ERROR"
            )
