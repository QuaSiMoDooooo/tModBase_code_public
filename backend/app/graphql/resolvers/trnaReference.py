
import asyncio
import time
from typing import List, Optional, cast

import strawberry
from strawberry.scalars import JSON

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.referenceDetail import ReferenceDetailList, ReferenceDetailResponse
from app.graphql.utils import get_selected_columns
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService

# app/graphql/resolvers/reference.py

@strawberry.type
class TrnaRefenceQuery:

    @strawberry.field
    async def trna_reference(
        self, 
        info: strawberry.Info, 
        species: str, 
        name: str
    ) -> ReferenceDetailResponse:
        """GraphQL 統一接口：根據物種名和 tRNA 名獲取參考序列詳情"""
        try:
            start_time = time.time()
            request = info.context.get("request") # 1. 提取請求上下文

            # 延遲導入模型，防止循環引用
            from app.models.hg38 import HG38
            from app.models.mm39 import MM39
            from app.models.sce import SCE
            from app.graphql.utils import get_selected_columns

            # 物種到模型的內部映射
            species_map = {
                "Homo sapiens": (HG38, "Homo sapiens"),
                "Mus musculus": (MM39, "Mus musculus"),
                "Saccharomyces cerevisiae": (SCE, "Saccharomyces cerevisiae")
            }

            if species not in species_map:
                return ErrorMessage(message=f"Unsupported species: {species}", code="INVALID_SPECIES")

            db = info.context["db"]
            model_class, label = species_map[species]
            
            # 2. 執行業務邏輯
            data, error = await DatasetService.get_hg38_mm39_sce_reference_logic(db, model_class, label, name)
            
            if error:
                return ErrorMessage(message=str(error), code="REF_QUERY_ERROR")

            # 3. [核心重構]：規範化埋點
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            selected_cols = get_selected_columns(info)

            asyncio.create_task(TrackingService.push_query_log(
                event="trna_reference_query",        # 統一事件名
                trace_id=trace_id,                   # 鏈路追蹤
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(data) if data else 0,
                request=request,                     # 自動記錄 Session/URL
                metadata={                           # 業務元數據桶
                    "species": species,
                    "trna_name": name,
                    "target_model": model_class.__name__,
                    "selected_fields": selected_cols 
                }
            ))

            # 4. 返回數據 (確保 ReferenceDetailList 繼承了 BaseResponse)
            return ReferenceDetailList(
                items=cast(List[JSON], data),
                total_count=len(data) if data else 0,
                trace_id=trace_id # 顯式透傳 trace_id
            )

        except Exception as e:
            return ErrorMessage(
                message=f"Reference Resolver Error: {str(e)}", 
                code="INTERNAL_ERROR"
            )
