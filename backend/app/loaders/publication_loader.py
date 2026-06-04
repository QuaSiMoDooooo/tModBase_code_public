from typing import List, Optional
from aiodataloader import DataLoader
from sqlalchemy import select
from app.models.publication import Publication  # 導入你的 Model

class PublicationLoader(DataLoader):
    def __init__(self, db):
        super().__init__()
        self.db = db

    async def batch_load_fn(self, keys: List[str]) -> List[Optional[Publication]]:
        """
        keys: 傳入的 accession (PMID) 列表
        """
        if not keys:
            return []
        # 1. 批量查詢
        stmt = select(Publication).where(Publication.accession.in_(keys))
        res = await self.db.execute(stmt)
        
        # 建立映射確保順序一致
        # scalars().all() 拿回的是 Publication 對象列表
        publications = res.scalars().all()
        mapping = {p.accession: p for p in publications}
        
        # 3. ⚠️ 關鍵：必須按照輸入的 keys 順序返回結果，找不到的返回 None
        return [mapping.get(k) for k in keys]


