
import asyncio
import time


from sqlalchemy import func, select
import strawberry

from app.graphql.types.base import ErrorMessage, PaginationInput
from app.graphql.types.datasetPublicationItem import DatasetPublicationItem, DatasetPublicationList, DatasetPublicationResult
from app.graphql.utils import get_selected_columns
from app.models.dataset_publication import DatasetPublication
from app.services.dataset_service import DatasetService
from app.services.tracking_service import TrackingService


from typing import Optional, List


# app/graphql/resolvers/publication.py

@strawberry.type
class DatasetPublicationsQuery:

    @strawberry.field(name="dataset_publications")
    async def dataset_publications(
        self, 
        info: strawberry.Info, 
        name: str, 
        page: Optional[PaginationInput] = None
    ) -> DatasetPublicationResult:
        """根据数据集名称获取其关联文献列表"""
        try:
            start_time = time.time()
            db = info.context["db"]
            # 💡 從 context 獲取剛剛註冊的 loader
            pub_loader = info.context["publication_loader"]
            request = info.context.get("request") # 1. 提取请求上下文

            limit = page.limit if page else 10
            offset = page.offset if page else 0

            # 1. 计算总数 (由于去掉了 Join，这里只查关联表，速度飞快)
            count_stmt = select(func.count()).select_from(DatasetPublication).where(DatasetPublication.name == name)
            total_count = (await db.execute(count_stmt)).scalar() or 0
            # --- 步驟 A：只查關聯表（輕量級） ---
            # 原本這裡會 JOIN 80 個字段的 Publication 大表，現在只查 PMID
            stmt = (
                select(DatasetPublication)
                .where(DatasetPublication.name == name)
                .limit(limit)
                .offset(offset)
            )

            # 同步計算 total_count (略，可保留原 service 邏輯但去掉 JOIN)
            res = await db.execute(stmt)
            rel_rows = res.scalars().all() 
            
            # --- 步驟 B：利用 Dataloader 加載文獻詳情 ---
            items = []
            for rel in rel_rows:
                if not rel.PMID:
                    continue
                # 💡 這裡不會立刻觸發查詢！
                # Dataloader 會在同一個事件循環中收集所有的 PMID
                # 最後只發送一條 SELECT ... WHERE accession IN (...)
                pub_deferred = await pub_loader.load(rel.PMID)
                
                if pub_deferred:
                    # 這裡調用你模型裡的 to_dict 或手動構造 Item
                    # items.append(DatasetPublicationItem.from_model(pub_deferred, rel))
                    # 使用剛才定義的自動映射方法
                    items.append(DatasetPublicationItem.from_model(pub_deferred, rel))

            # 3. [核心重构]：规范化埋点
            trace_id = getattr(request.state, "trace_id", "N/A") if request else "N/A"
            
            asyncio.create_task(TrackingService.push_query_log(
                event="dataset_publication_query",    # 统一事件名
                trace_id=trace_id,                    # 链路追踪
                latency_ms=round((time.time() - start_time) * 1000, 2),
                data_count=len(items),
                request=request,                      # 自动记录 Session/URL
                metadata={                            # 业务元数据桶
                    "dataset": name,
                    "query_strategy": "aiodataloader", # 标记已重构
                    "total_found": total_count
                }
            ))

            return DatasetPublicationList(
                items=items,
                total_count=total_count,
                has_more=(offset + len(items)) < total_count,
                trace_id=trace_id # 显式透传 trace_id
            )
        except Exception as e:
            # 记录真实报错，方便调试
            print(f"[DataLoader Error]: {str(e)}")
            return ErrorMessage(message=f"DatasetPub Resolver Error: {str(e)}", code="INTERNAL_ERROR")
