
import asyncio
import time
from typing import Optional, cast

import strawberry

from app.graphql.types.base import ErrorMessage
from app.graphql.types.positionAnalysis import PositionAnalysisList, PositionAnalysisResponse, PositionAnalysisType
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService



# app/graphql/resolvers/analysis.py

@strawberry.type
class PositionAnalysisQuery:
       
    @strawberry.field(name="position_analysis_query")
    async def position_analysis_query(
        self, 
        info: strawberry.Info, 
        datasetA: str, 
        datasetB: str, 
        mode: str = "intersection" 
    ) -> PositionAnalysisResponse:
        try:
            start_time = time.time()
            db = info.context["db"]
            request = info.context.get("request") # 1. 获取请求上下文

            # 1. 业务逻辑：调用 O(N) 复杂度的分析
            results = await DatasetService.get_db_analysis(
                db, 
                dataset_a=datasetA, 
                dataset_b=datasetB, 
                mode=mode
            )

            # 2. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="position_analysis_query",     # 事件名规范
                trace_id=trace_id,                   # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(results),
                request=request,                     # 自动记录 Session/URL
                metadata={                           # 业务元数据收纳桶
                    "dataset_a": datasetA,
                    "dataset_b": datasetB,
                    "mode": mode,
                    "analysis_type": "cross_dataset",
                    "selected_fields": get_selected_columns(info)
                }
            ))

            # 3. 转换并返回
            items = [
                obj for r in results 
                if (obj := PositionAnalysisType.from_dict(r)) is not None
            ]

            # 确保 PositionAnalysisList 继承了 BaseResponse
            return PositionAnalysisList(
                items=items, 
                total_count=len(items),
                trace_id=trace_id # 显式传递 trace_id 给前端
            )

        except Exception as e:
            return ErrorMessage(message=f"Position Analysis Resolver Error: {str(e)}")



# 这个 Resolver 非常典型，它涉及了跨数据集（datasetA/B）和分析模式（mode）。在你的「 DuckDB 监控系统」中，这种「交叉对比」的操作频率和耗时是衡量系统核心性能的关键。作为 20 人团队的负责人，通过这次重构，你可以统一「分析类」接口的元数据结构，让未来的 AI 能够识别出：“用户最常拿哪两个数据集做 intersection（交集）分析”。
# 💡 架构师笔记：为何要将业务字段“深埋”在 metadata？DuckDB 查询效率：当你有了 100 万条日志，你想统计 datasetA 为某种特定数据的频率。如果你之前是平铺字段，DuckDB 的表会变得非常宽（几百列）。现在通过 JSON 存储 metadata，DuckDB 可以利用其 JSON 指针 快速定位，表结构永远保持精简。管理透明度：对于那 20 位实验人员，如果他们抱怨“对比两个大数据集太慢”，你可以通过日志里的 latency_ms 和 metadata 里的 datasetA/B 规模，迅速定位是哪个数据集的索引没做好。零宕机扩展：如果明天你想增加一个 threshold 参数，直接在 metadata 里加就行，数据同步脚本和数据库表都不用改。