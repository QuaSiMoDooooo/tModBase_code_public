from sqlalchemy import select
from strawberry.dataloader import DataLoader

from app.core.database import AsyncSessionLocal
from app.models.publication import Publication

async def load_publications_by_dataset(keys: list[str]):
    # keys 是传入的一组 Dataset Names
    # 架构师思维：用一次 IN 查询解决 N+1 问题
    async with AsyncSessionLocal() as db:
        res = await db.execute(
            select(Publication).where(Publication.dataset_name.in_(keys))
        )
        data = res.scalars().all()
        
        # 必须返回和 keys 顺序一致的列表
        result_map = {key: [] for key in keys}
        for item in data:
            result_map[item.dataset_name].append(item)
        return [result_map[key] for key in keys]

# 在 context 中注册
# pub_loader = DataLoader(load_fn=load_publications_by_dataset)
