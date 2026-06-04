import asyncio
import json
from fastapi import UploadFile
from sqlalchemy import select, func, or_, inspect
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Entity, Modomics, ModificationEntry, Enzyme, ModificationEnzyme, TrnaExpression, Position, DatasetEntry, HG38, SCE, MM39, TS, TsModification, Disease, LCMS, SNP, Publication, EnzymePublication, DatasetPublication, RMP,TrnaDE, RmpDE, PositionNew
from app.core.constants import get_species_by_dataset
from sqlalchemy.orm import undefer, load_only 
from app.core.redis import redis_manager
from typing import Any, Dict, Set
from app.core.constants import SPECIES_CONVERT
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from typing import Any, List, Optional, Tuple
import pandas as pd
import io 
import uuid 
from pathlib import Path 
import aiofiles
from collections.abc import Iterable, Sequence 
import numpy as np
import subprocess
import shutil
import os


PROJECT_ROOT = Path(__file__).resolve().parents[3]
UPLOAD_DIR = Path(os.getenv("TMODBASE_UPLOAD_DIR", PROJECT_ROOT / "runtime" / "upload"))
PSEUDO_BASE_DIR = Path(os.getenv("TMODBASE_PSEUDO_DIR", PROJECT_ROOT / "runtime" / "pseudo"))


class DatasetService:
    @staticmethod
    async def get_all_dataset_views_data(db: AsyncSession, limit: int = 100, offset: int = 0):
        """
        重构原 Flask: /get-dataset-views
        获取 entity 表全量数据（强制分页）
        """
        try:
            # 1. 构建基础查询
            stmt = select(Entity).order_by(Entity.id.asc())

            # 2. 统计总数 (用于前端分页器)
            count_stmt = select(func.count()).select_from(stmt.subquery())
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 3. 执行分页
            result = await db.execute(stmt.limit(limit).offset(offset))
            entities = result.scalars().all()

            return entities, total_count, None
        except Exception as e:
            print(f"[DB ERROR] In get_all_dataset_views_data: {e}")
            return [], 0, e

    @staticmethod
    async def get_dataset_view_data(db: AsyncSession, dataset: str, modomics_load_options=None):
        # 💡 1. 统一 ID 格式：将前端可能的 '~' 还原为数据库通用的 '-' 进行查询
        # 如果数据库存的是 '~'，则反过来。建议后端在这里做一次“强力容错”
        search_id = dataset.replace("~", "-")

        redis = redis_manager.client
        # 1. 尝试直接从 Redis 获取完整组装后的结果 (Key 包含 dataset)
        cache_key_view = f"view:{search_id}"

        # 1. 嘗試從 Redis 獲取 (緩存的是已經清洗過的 JSON)
        if redis:
            cache_view = await redis.get(cache_key_view)
            if cache_view:
                data = json.loads(cache_view)
                # 注意：这里返回的是 dict 列表，Resolver 中的 EntityType.from_model 需要兼容 dict
                if data:
                    return data, None

        # 1. 解析物种
        # --- 缓存缺失，开始逻辑处理 ---
        species_full_name = get_species_by_dataset(dataset)
        if not species_full_name:
            return [], "Unsupported species or invalid format"

        try:
            # 2. 查询 Modomics Map (优先查物种级缓存)
            # 因为多个 dataset 可能属于同一个 species，缓存 mod_map 收益极高
            cache_key_mod = f"modmap:{species_full_name}"
            mod_map = {}

            if redis:
                cache_mod = await redis.get(cache_key_mod)
                if cache_mod:
                    mod_map = json.loads(cache_mod)

            if not mod_map:
                # 缓存没有，查库
                stmt_mod = select(Modomics).where(Modomics.species == species_full_name)
                # 如果是 GraphQL 模式，此时的 modomics_load_options 
                # 已经在 Resolver 层通过修改后的 utils 包含了必需字段
                if modomics_load_options:
                    stmt_mod = stmt_mod.options(modomics_load_options)
                else:
                    # REST 模式手动指定
                    stmt_mod = stmt_mod.options(load_only(Modomics.name, Modomics.modified_sequence))

                res_mod = await db.execute(stmt_mod)
                # 此时 scalars().all() 是安全的，因为 name 必在 SELECT 中
                mod_results = res_mod.scalars().all()      
                mod_map = {m.name: m.modified_sequence for m in mod_results}

                # 回写物种缓存 (存 12 小时，因为修饰库很少变)
                if redis:
                    await redis.setex(cache_key_mod, 43200, json.dumps(mod_map))

            # 3. 查询 Entity (串行执行)
            stmt_entity = select(Entity).where(Entity.dataset == search_id)
            res_entity = await db.execute(stmt_entity)
            entities = res_entity.scalars().all()
            
            if not entities:
                # 💡 调试：如果还是没数据，尝试用原始 dataset 再查一遍（兼容性兜底）
                stmt_entity = select(Entity).where(Entity.dataset == dataset)
                res_entity = await db.execute(stmt_entity)
                entities = res_entity.scalars().all()

            # 4. 组装数据并准备序列化
            final_data = []

            # 定義需要「字符串 -> 列表」的字段
            array_fields = {
                "cov", "stop", "mismatch", "per_mismatch", 
                "cov_ng", "stop_ng", "mismatch_ng", "per_mismatch_ng"
            }

            for e in entities:
                # 转换模型为字典，方便存 Redis 和返回
                e_dict = {c.key: getattr(e, c.key) for c in inspect(e).mapper.column_attrs}

                # 對每個字段進行脫殼處理
                for field in array_fields:
                    raw_val = e_dict.get(field)
                    if isinstance(raw_val, str) and raw_val.startswith('['):
                        try:
                            # 兼容 MySQL 單引號，清洗後變成真正的 Python List
                            e_dict[field] = json.loads(raw_val.replace("'", '"'))
                        except:
                            e_dict[field] = []
                    elif raw_val is None:
                        e_dict[field] = []
                        
                e_dict["modified_sequence"] = mod_map.get(e.raw_name, "")
                final_data.append(e_dict)
            # 5 写入结果缓存(存1小时)
            if redis and final_data:
                await redis.setex(cache_key_view, 3600, json.dumps(final_data))
            # 显示返回
            return final_data, None 
        except Exception as e:
            # 增加异常捕获，防止函数由于报错直接抛出而没返回元组
            return [], str(e)


    @staticmethod
    async def get_all_dataset_entries(db: AsyncSession):

        cache_key = "cache:all_dataset_entries"
        redis = redis_manager.client

        # 1.尝试获取缓存
        if redis:
            cached = await redis.get(cache_key)
            if cached:
                # 返回解包后的字典
                return [DatasetEntry(**d) for d in json.loads(cached)]
            

        # 2 缓存失效， 查库
        """获取所有数据集元数据列表"""

        stmt = select(DatasetEntry).order_by(DatasetEntry.id.desc())
        result = await db.execute(stmt)
        entries = result.scalars().all()

        # 3 异步写入缓存 不阻塞返回
        if redis and entries:
            data_to_cache = []
            # 使用 inspect 来获取正确的 Python 属性映射
            mapper = inspect(DatasetEntry) 
            
            for e in entries:
                # c.key 拿到的是 'under_construction'
                # c.name 拿到的是 'under_construction?'
                item = {c.key: getattr(e, c.key) for c in mapper.column_attrs}
                data_to_cache.append(item)
            
            await redis.setex(cache_key, 3600, json.dumps(data_to_cache))
        return entries


    @staticmethod
    async def get_modomics_name_data(
        db: AsyncSession, 
        name: str, 
        limit: int = 100, 
        offset: int = 0,
        modomics_load_options: Any = None
    ):
        try:
            # 1. 直接查全量（因为只有 114 行，全查出来非常快）
            stmt = select(Modomics)

            if modomics_load_options:
                stmt = stmt.options(*modomics_load_options)

            result = await db.execute(stmt)
            all_rows = result.scalars().all()

            # 2. 在 Python 内存中过滤（114 行循环 split 几乎不耗时）
            matched = []
            for row in all_rows:
                if row.modified_sequence:
                    # 模拟你原来的 split(";") 逻辑
                    if name in row.modified_sequence.split(";"):
                        matched.append(row)

            # 3. 手动处理分页
            total_count = len(matched)
            paged_data = matched[offset : offset + limit]

            return paged_data, total_count, None
        except Exception as e:
            return [], 0, e


    @staticmethod
    async def get_modomics_species_data(
        db: AsyncSession,
        species: str, 
        limit: int = 100,
        offset: int = 0,
        modomics_load_options: Any = None
    ):
        try:
            # 1. 查询该表所有数据
            stmt = select(Modomics)
            if modomics_load_options:
                stmt = stmt.options(*modomics_load_options)
            
            result = await db.execute(stmt)
            all_rows = result.scalars().all()

            # 2 按物种过滤
            matched = [row for row in all_rows if row.species == species]

            # 3 计算分页
            total_count = len(matched)
            paged_data = matched[offset: offset + limit]

            return paged_data, total_count, None
        
        except Exception as e:
            print(f"[DB ERROR] In get_modomics_species_data: {e}")
            return [], 0, e
        

    @staticmethod
    async def get_dataset_summary_data(db: AsyncSession, dataset_name: str):
        """
        重构原 Flask: /get-dataset-summary/<name>
        根据 dataset 标识符获取元数据摘要
        """
        try:
            # 精确匹配 dataset 字段
            stmt = select(DatasetEntry).where(DatasetEntry.dataset == dataset_name)
            result = await db.execute(stmt)
            # 获取所有匹配项（通常一个 dataset 只有一行摘要）
            entries = result.scalars().all()


            # 💡 如果一個 dataset 只有一條摘要（如截圖所示），可以在這裡做檢查
            # 如果未來要加 Redis 緩存，邏輯應該加在這裡
            
            total_count = len(entries)
            return entries, total_count, None
        except Exception as e:
            print(f"[DB ERROR] In get_dataset_summary_data: {e}")
            return [], 0, f"DB_QUERY_FAILED: {str(e)}"    
        
    
    @staticmethod
    async def get_modification_entry_data(db: AsyncSession):
        cache_key = "cache:modifications_entry_data"
        redis = redis_manager.client

        # 1. 尝试获取缓存
        if redis:
            try:
                cached = await redis.get(cache_key)
                if cached:
                    return [ModificationEntry(**d) for d in json.loads(cached)], None
            except Exception as e:
                print(f"[REDIS ERROR] {e}")

        # 2. 缓存失效，查库
        try:
            stmt = select(ModificationEntry).order_by(ModificationEntry.mod_id.asc())
            result = await db.execute(stmt)
            entries = result.scalars().all()

            # 3. 异步回写缓存 (1小时过期)
            if redis and entries:
                mapper = inspect(ModificationEntry)
                data_to_cache = [
                    {c.key: getattr(e, c.key) for c in mapper.column_attrs}
                    for e in entries
                ]
                await redis.setex(cache_key, 3600, json.dumps(data_to_cache))
            
            return entries, None
        except Exception as e:
            return [], e   
        

    @staticmethod
    async def get_modification_summary_data(db: AsyncSession, mod_name: str):
        """
        重构原 Flask: /get-modification-summary/<name>
        根据 mod_name 获取修饰字典详情
        """
        try:
            # 精确匹配 mod_name 字段
            stmt = select(ModificationEntry).where(ModificationEntry.mod_name == mod_name)
            result = await db.execute(stmt)
            entries = result.scalars().all()
            
            return entries, len(entries), None
        except Exception as e:
            print(f"[DB ERROR] In get_modification_summary_data: {e}")
            return [], 0, e


    @staticmethod
    async def get_all_enzymes_data(db: AsyncSession):
        """重构原 Flask: /get-enzyme"""
        cache_key = "cache:all_enzymes_data"
        redis = redis_manager.client

        # 1. 尝试从 Redis 获取
        if redis:
            try:
                cached = await redis.get(cache_key)
                if cached:
                    return [Enzyme(**d) for d in json.loads(cached)], None
            except Exception as e:
                print(f"[REDIS ERROR] {e}")

        # 2. 缓存失效，执行异步查库
        try:
            stmt = select(Enzyme).order_by(Enzyme.id.asc())
            result = await db.execute(stmt)
            entries = result.scalars().all()

            # 3. 异步回写缓存 (过期时间 1 小时)
            if redis and entries:
                # 使用 mapper.column_attrs 自动抓取所有 Text 类型的动态内容
                mapper = inspect(Enzyme)
                data_to_cache = [
                    {c.key: getattr(e, c.key) for c in mapper.column_attrs}
                    for e in entries
                ]
                await redis.setex(cache_key, 3600, json.dumps(data_to_cache))
            
            return entries, None
        except Exception as e:
            return [], e
        

    @staticmethod
    async def get_enzyme_summary_data(db: AsyncSession, enz_name: str):
        """
        重构原 Flask: /get-enzyme-summary/<name>
        根据 enz_name 获取酶详情摘要
        """
        try:
            # 精确匹配 enz_name 字段
            stmt = select(Enzyme).where(Enzyme.enz_name == enz_name)
            result = await db.execute(stmt)
            entries = result.scalars().all()
            
            return entries, len(entries), None
        except Exception as e:
            print(f"[DB ERROR] In get_enzyme_summary_data: {e}")
            return [], 0, e


    @staticmethod
    async def get_related_enzyme_data(db: AsyncSession, mod_name: str, limit: int = 100, offset: int = 0):
        """
        重构原三表联合查询：
        查找与特定修饰名相关的酶及其详细信息
        """
        try:
            # 1. 构建 JOIN 语句
            # Enzyme JOIN ModificationEnzyme ON enz_name = enzyme_name
            # JOIN ModificationEntry ON modification_name = mod_name
            stmt = (
                select(Enzyme, ModificationEnzyme)
                .join(ModificationEnzyme, ModificationEnzyme.enzyme_name == Enzyme.enz_name)
                .join(ModificationEntry, ModificationEntry.mod_name == ModificationEnzyme.modification_name)
                .where(ModificationEntry.mod_name == mod_name)
            )

            # 2. 统计总数
            count_stmt = select(func.count()).select_from(stmt.subquery())
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 3. 分页获取结果
            result = await db.execute(stmt.limit(limit).offset(offset))
            # 注意：这里返回的是 Row 对象，包含 (Enzyme, ModificationEnzyme)
            rows = result.all()

            return rows, total_count, None
        except Exception as e:
            print(f"[DB ERROR] In get_related_enzyme_data: {e}")
            return [], 0, e


    @staticmethod
    async def get_related_modification_data(db: AsyncSession, enz_name: str, limit: int = 100, offset: int = 0):
        """
        重构原三表联合查询：
        查找与特定酶(Enzyme)相关的所有修饰(Modification)及其详细信息
        """
        try:
            # 1. 构建 JOIN 语句
            # ModificationEntry JOIN ModificationEnzyme ON mod_name = modification_name
            # JOIN Enzyme ON enzyme_name = enz_name
            stmt = (
                select(ModificationEntry, ModificationEnzyme)
                .join(ModificationEnzyme, ModificationEnzyme.modification_name == ModificationEntry.mod_name)
                .join(Enzyme, Enzyme.enz_name == ModificationEnzyme.enzyme_name)
                .where(Enzyme.enz_name == enz_name)
            )

            # 2. 统计总数
            count_stmt = select(func.count()).select_from(stmt.subquery())
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 3. 分页获取结果
            result = await db.execute(stmt.limit(limit).offset(offset))
            # 返回 (ModificationEntry, ModificationEnzyme) 的行对象列表
            rows = result.all()

            return rows, total_count, None
        except Exception as e:
            print(f"[DB ERROR] In get_related_modification_data: {e}")
            return [], 0, e
        

    @staticmethod
    async def get_trna_expression_data(
        db: AsyncSession, 
        name: str, 
        limit: int = 100, 
        offset: int = 0
    ):
        """
        重构原 Flask: /get-trna-expression/<name>
        注意：实现 - 到 ~ 的替换，以及 '以...开头' 的搜索逻辑
        """
        try:
            # 1. 还原原 Flask 逻辑：替换连字符
            processed_name = name.replace('-', '~')
            
            # 2. 构建前缀匹配查询：LIKE 'name%'
            # SQLAlchemy 中使用 .like(f"{value}%")
            stmt = select(TrnaExpression).where(
                TrnaExpression.name.like(f"{processed_name}%")
            )

            # 3. 统计总数
            count_stmt = select(func.count()).select_from(stmt.subquery())
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 4. 执行分页查询
            result = await db.execute(stmt.limit(limit).offset(offset))
            entities = result.scalars().all()

            return entities, total_count, None
        except Exception as e:
            print(f"[DB ERROR] In get_trna_expression_data: {e}")
            return [], 0, e


    @staticmethod
    async def get_species_position_data(
        db: AsyncSession, 
        species: str, 
        limit: int = 100, 
        offset: int = 0
    ):
        try:
            # 1. 物种全称转简称 (如 Human -> h)
            species_abb = SPECIES_CONVERT.get(species)
            if not species_abb:
                return [], 0, None

            # 2. 前缀匹配查询：LIKE 'abb%'
            stmt = select(Position).where(Position.position_id.like(f"{species_abb}%"))
            result = await db.execute(stmt)
            all_rows = result.scalars().all()

            # 3. 内存过滤逻辑 (还原原 Flask 的文本解析)
            matched = []
            for row in all_rows:
                if not row.text:
                    continue
                
                flag = 0
                # 预处理字符串以方便切分：将 "]," 替换为 "];"
                raw_text = row.text.replace("],", "];")
                parts = raw_text.split(";")
                
                for p in parts:
                    if ":" not in p: continue
                    try:
                        # 提取冒号后的数组部分，例如 "[0.1, 0.2, 0, 0]"
                        array_str = p.split(":")[1]
                        # 使用 json.loads 替代 eval，更安全
                        arr = json.loads(array_str)
                        # 💡 核心修复：只累加前 4 个碱基信号，跳过第 5 个计数位
                        # 这样就能完美对齐老代码的 s = arr[0]+arr[1]+arr[2]+arr[3]
                        if len(arr) >= 4:
                            base_signal_sum = sum(arr[:4]) 
                            if base_signal_sum > 0.15:
                                flag += 1   
                    except:
                        continue
                
                if flag > 0:
                    matched.append(row)

            # 4. 分页处理
            total_count = len(matched)
            paged_data = matched[offset : offset + limit]

            return paged_data, total_count, None
        except Exception as e:
            print(f"[DB ERROR] In get_species_position_data: {e}")
            return [], 0, e
        

    @staticmethod
    async def get_all_hg38_data(db: AsyncSession, limit: int = 100, offset: int = 0):
        """重构原 Flask: /get-hsa"""
        cache_key = f"cache:hg38_data:l{limit}:o{offset}"
        redis = redis_manager.client

        # 1. 尝试从 Redis 获取
        if redis:
            try:
                cached = await redis.get(cache_key)
                if cached:
                    data = json.loads(cached)
                    return [HG38(**d) for d in data["items"]], data["total_count"], None
            except Exception as e:
                print(f"[REDIS ERROR] {e}")

        # 2. 缓存失效，执行数据库查询
        try:
            # 统计总数
            count_stmt = select(func.count()).select_from(HG38)
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 分页查数据
            stmt = select(HG38).order_by(HG38.id.asc()).limit(limit).offset(offset)
            result = await db.execute(stmt)
            entries = result.scalars().all()

            # 3. 异步回写缓存 (1小时)
            if redis and entries:
                mapper = inspect(HG38)
                data_to_cache = {
                    "items": [{c.key: getattr(e, c.key) for c in mapper.column_attrs} for e in entries],
                    "total_count": total_count
                }
                await redis.setex(cache_key, 3600, json.dumps(data_to_cache))
            
            return entries, total_count, None
        except Exception as e:
            return [], 0, e
        

    @staticmethod
    async def get_all_sce_data(db: AsyncSession, limit: int = 100, offset: int = 0):
        """重构原 Flask: /get-sce (酿酒酵母参考数据)"""
        cache_key = f"cache:sce_data:l{limit}:o{offset}"
        redis = redis_manager.client

        # 1. 尝试获取缓存
        if redis:
            try:
                cached = await redis.get(cache_key)
                if cached:
                    data = json.loads(cached)
                    return [SCE(**d) for d in data["items"]], data["total_count"], None
            except Exception as e:
                print(f"[REDIS ERROR] {e}")

        # 2. 缓存失效，执行 DB 查询
        try:
            # 统计总数
            count_stmt = select(func.count()).select_from(SCE)
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 分页查询
            stmt = select(SCE).order_by(SCE.id.asc()).limit(limit).offset(offset)
            result = await db.execute(stmt)
            entries = result.scalars().all()

            # 3. 异步回写缓存 (1小时过期)
            if redis and entries:
                mapper = inspect(SCE)
                data_to_cache = {
                    "items": [{c.key: getattr(e, c.key) for c in mapper.column_attrs} for e in entries],
                    "total_count": total_count
                }
                await redis.setex(cache_key, 3600, json.dumps(data_to_cache))
            
            return entries, total_count, None
        except Exception as e:
            return [], 0, e


    @staticmethod
    async def get_all_mm39_data(db: AsyncSession, limit: int = 100, offset: int = 0):
        """重构原 Flask: /get-mmu (小鼠参考数据)"""
        cache_key = f"cache:mm39_data:l{limit}:o{offset}"
        redis = redis_manager.client

        # 1. 尝试从 Redis 获取
        if redis:
            try:
                cached = await redis.get(cache_key)
                if cached:
                    data = json.loads(cached)
                    return [MM39(**d) for d in data["items"]], data["total_count"], None
            except Exception as e:
                print(f"[REDIS ERROR] {e}")

        # 2. 缓存失效，执行 DB 查询
        try:
            # 获取总数
            count_stmt = select(func.count()).select_from(MM39)
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 分页查询
            stmt = select(MM39).order_by(MM39.id.asc()).limit(limit).offset(offset)
            result = await db.execute(stmt)
            entries = result.scalars().all()

            # 3. 异步写入缓存 (1小时)
            if redis and entries:
                mapper = inspect(MM39)
                data_to_cache = {
                    "items": [{c.key: getattr(e, c.key) for c in mapper.column_attrs} for e in entries],
                    "total_count": total_count
                }
                await redis.setex(cache_key, 3600, json.dumps(data_to_cache))
            
            return entries, total_count, None
        except Exception as e:
            return [], 0, e


    @staticmethod
    async def get_all_ts_data(db: AsyncSession, limit: int = 100, offset: int = 0):
        """重构原 Flask: /get-ts (tsRNA 数据)"""
        cache_key = f"cache:ts_data:l{limit}:o{offset}"
        redis = redis_manager.client

        # 1. 尝试从 Redis 获取
        if redis:
            try:
                cached = await redis.get(cache_key)
                if cached:
                    data = json.loads(cached)
                    return [TS(**d) for d in data["items"]], data["total_count"], None
            except Exception as e:
                print(f"[REDIS ERROR] {e}")

        # 2. 缓存失效，查库
        try:
            # 统计总数
            count_stmt = select(func.count()).select_from(TS)
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 分页查询数据
            stmt = select(TS).order_by(TS.id.asc()).limit(limit).offset(offset)
            result = await db.execute(stmt)
            entries = result.scalars().all()

            # 3. 异步回写缓存 (1小时)
            if redis and entries:
                mapper = inspect(TS)
                data_to_cache = {
                    "items": [{c.key: getattr(e, c.key) for c in mapper.column_attrs} for e in entries],
                    "total_count": total_count
                }
                await redis.setex(cache_key, 3600, json.dumps(data_to_cache))
            
            return entries, total_count, None
        except Exception as e:
            return [], 0, e


    @staticmethod
    async def get_ts_modification_data(db: AsyncSession, limit: int = 100, offset: int = 0):
        """重构原 Flask: /get-ts-to-mod"""
        cache_key = f"cache:ts_mod_data:l{limit}:o{offset}"
        redis = redis_manager.client

        if redis:
            try:
                cached = await redis.get(cache_key)
                if cached:
                    data = json.loads(cached)
                    # 反序列化为模型对象列表
                    return [TsModification(**item) for item in data["items"]], data["total_count"], None
            except Exception as e:
                print(f"[REDIS ERROR] {e}")

        try:
            # 1. 统计总数
            count_stmt = select(func.count()).select_from(TsModification)
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 2. 分页查询
            stmt = select(TsModification).order_by(TsModification.id.asc()).limit(limit).offset(offset)
            result = await db.execute(stmt)
            entries = result.scalars().all()

            # 3. 异步回写缓存
            if redis and entries:
                # 注意：由于 Model 中用了别名映射，这里需使用 c.key 确保存入的是下划线 key
                data_to_cache = {
                    "items": [{c.key: getattr(e, c.key) for c in inspect(e).mapper.column_attrs} for e in entries],
                    "total_count": total_count
                }
                await redis.setex(cache_key, 3600, json.dumps(data_to_cache))
            
            return entries, total_count, None
        except Exception as e:
            return [], 0, e


    @staticmethod
    async def get_all_disease_data(db: AsyncSession, limit: int = 100, offset: int = 0):
        """重构原 Flask: /get-disease (疾病关联数据)"""
        cache_key = f"cache:disease_data:l{limit}:o{offset}"
        redis = redis_manager.client

        if redis:
            try:
                cached = await redis.get(cache_key)
                if cached:
                    data = json.loads(cached)
                    return [Disease(**item) for item in data["items"]], data["total_count"], None
            except Exception as e:
                print(f"[REDIS ERROR] {e}")

        try:
            # 1. 统计总数
            count_stmt = select(func.count()).select_from(Disease)
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 2. 分页查询
            stmt = select(Disease).order_by(Disease.id.asc()).limit(limit).offset(offset)
            result = await db.execute(stmt)
            entries = result.scalars().all()

            # 3. 异步回写缓存 (存入 2026 年优化的下划线 Key 结构)
            if redis and entries:
                data_to_cache = {
                    "items": [{c.key: getattr(e, c.key) for c in inspect(e).mapper.column_attrs} for e in entries],
                    "total_count": total_count
                }
                await redis.setex(cache_key, 3600, json.dumps(data_to_cache))
            
            return entries, total_count, None
        except Exception as e:
            return [], 0, e


    @staticmethod
    async def get_all_lcms_data(db: AsyncSession, limit: int = 100, offset: int = 0):
        """重构原 Flask: /get-lcms (LC-MS 实验数据)"""
        cache_key = f"cache:lcms_data:l{limit}:o{offset}"
        redis = redis_manager.client

        if redis:
            try:
                cached = await redis.get(cache_key)
                if cached:
                    data = json.loads(cached)
                    return [LCMS(**item) for item in data["items"]], data["total_count"], None
            except Exception as e:
                print(f"[REDIS ERROR] {e}")

        try:
            # 1. 统计总数
            count_stmt = select(func.count()).select_from(LCMS)
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 2. 分页查询
            stmt = select(LCMS).order_by(LCMS.index.asc()).limit(limit).offset(offset)
            result = await db.execute(stmt)
            entries = result.scalars().all()

            # 3. 异步回写缓存 (1小时)
            if redis and entries:
                data_to_cache = {
                    "items": [{c.key: getattr(e, c.key) for c in inspect(e).mapper.column_attrs} for e in entries],
                    "total_count": total_count
                }
                await redis.setex(cache_key, 3600, json.dumps(data_to_cache))
            
            return entries, total_count, None
        except Exception as e:
            return [], 0, e
        
    # @staticmethod
    # async def get_trna_view_chart_data(db: AsyncSession, name: str, dataset: str):
    #     """
    #     重构原 Flask: /get-trna-view-chart/<name>/<dataset>
    #     根据名称和数据集精确查询 entity 表中的图表数据
    #     """
    #     try:
    #         # 双条件精确匹配
    #         stmt = select(Entity).where(
    #             Entity.dataset == dataset,
    #             Entity.name == name
    #         )
    #         result = await db.execute(stmt)
    #         entities = result.scalars().all()
            
    #         return entities, len(entities), None
    #     except Exception as e:
    #         print(f"[DB ERROR] In get_trna_view_chart_data: {e}")
    #         return [], 0, e
    @staticmethod
    async def get_trna_view_chart_data(db: AsyncSession, name: str, dataset: str):
        """
        重构原 Flask: /get-trna-view-chart/<name>/<dataset>
        根据名称和数据集精确查询 entity 表中的图表数据
        """
        try:
            dataset_norm = (dataset or "").replace("-", "~")
            name_norm = (name or "").replace("-", "_")

            stmt = select(Entity).where(
                Entity.dataset == dataset_norm,
                or_(
                    Entity.name == name_norm,
                    Entity.raw_name == name_norm,
                ),
            )
            result = await db.execute(stmt)
            entities = result.scalars().all()

            return entities, len(entities), None
        except Exception as e:
            print(f"[DB ERROR] In get_trna_view_chart_data: {e}")
            return [], 0, e


    @staticmethod
    async def get_tissue_analysis_data(db: AsyncSession, datasets: str, name: str, base: str):
        """
        重构原 Flask: /get-tissue/<datasets>/<name>/<base>
        支持多数据集并行查询与 per_mismatch 动态解析
        """
        try:
            # 1. 解析数据集列表
            datasets_list = [d.strip() for d in datasets.split(";") if d.strip()]
            
            # 2. 使用 IN 子句优化查询 (替代原循环查询)
            stmt = select(Entity).where(
                Entity.dataset.in_(datasets_list),
                Entity.name == name
            )
            result = await db.execute(stmt)
            entities = result.scalars().all()

            # 3. 核心计算逻辑
            base_to_index = {"A": 0, "C": 1, "G": 2, "T": 3}
            final_result = []

            for row in entities:
                # 构造 dataset 标识 JSON
                dataset_label = json.dumps({"dataset": row.dataset})
                
                # 解析 per_mismatch (假设存的是 JSON 字符串)
                if not row.per_mismatch: continue
                per_mismatch_list = json.loads(row.per_mismatch)

                for pos_idx, position_data in enumerate(per_mismatch_list):
                    # 根据 base 类型计算 value
                    if base == 'Overall':
                        # 前四个维度求和
                        value = sum(position_data[:4])
                    else:
                        # 提取特定碱基索引的值
                        idx = base_to_index.get(base)
                        value = position_data[idx] if idx is not None else 0
                    
                    # 保持原 Flask 返回格式: [标签, 索引, 数值]
                    final_result.append([dataset_label, pos_idx, value])

            return final_result, len(final_result), None
        except Exception as e:
            print(f"[DB ERROR] In get_tissue_analysis_data: {e}")
            return [], 0, e
        
    @staticmethod
    async def get_trna_entry_data(db: AsyncSession, species: str, name: str):
        """
        重构原 Flask: /get-trna-entry/<species>/<name>
        根据物种动态选择数据库表 (hg38/mm39/sce)
        """
        # 1. 建立物种与模型的映射关系
        species_map = {
            "Homo sapiens": HG38,
            "Mus musculus": MM39,
            "Saccharomyces cerevisiae": SCE
        }
        
        # 2. 获取对应模型，默认为 HG38
        model = species_map.get(species, HG38)
        
        try:
            # 3. 执行精确名称查询
            # stmt = select(model).where(model.name == name)

            # 💡 核心修改：不管前端传什么，我同时去匹配数据库的 name 和 raw_name
            # 这样就算前端传的是 tRNA-Ala-TGC-1 还是 tRNA_Ala_TGC_1 都能搜到
            stmt = select(model).where(
                or_(
                    model.name == name,
                    model.raw_name == name,
                    model.name == name.replace("-", "_"), # 自动兼容转换
                    model.raw_name == name.replace("_", "-") # 自动兼容转换
                )
            )
            result = await db.execute(stmt)
            entities = result.scalars().all()
            print(f"🔍 [Backend Debug] Searching for: {name} | Found: {len(entities)} rows") 
            return entities, len(entities), model, None
        except Exception as e:
            print(f"[DB ERROR] In get_trna_entry_data: {e}")
            return [], 0, None, e

# ('/get-heatmap/<dataset>/<base>/<gap>/rowname')
# 其核心任务是计算热图的行排序。
# 该接口执行了以下逻辑：
# 从数据库拉取特定数据集的所有 entity 数据。
# 根据 base（碱基）和 gap（是否含空位）参数解析 JSON。
# 利用 Pandas 构建矩阵，并使用 Seaborn (clustermap) 进行层次聚类（Hierarchical Clustering）。
# 仅返回聚类后的行名（rownames），以便前端图表按此顺序渲染。

    @staticmethod
    async def get_heatmap_row_order(db: AsyncSession, dataset: str, base: str, gap: str):
        """
        重构原 Flask: /get-heatmap/<dataset>/<base>/<gap>/rowname
        执行层次聚类并返回排序后的行名
        """
        try:
            # 1. 异步获取数据集下所有 tRNA 记录
            stmt = select(Entity).where(Entity.dataset == dataset)
            result = await db.execute(stmt)
            entities = result.scalars().all()
            
            if not entities:
                return [], 0, None

            # 2. 准备矩阵数据
            base_to_index = {"A": 0, "C": 1, "G": 2, "T": 3}
            processed_data = []
            all_names = set()

            for row in entities:
                name = row.name.replace("_", "-")
                all_names.add(name)
                
                # 根据 gap 参数选择数据列
                raw_json = row.per_mismatch_ng if gap == 'nogap' else row.per_mismatch
                if not raw_json: continue
                
                per_mismatch_list = json.loads(raw_json)
                
                for idx, pos_data in enumerate(per_mismatch_list):
                    # 计算值
                    if base == 'Overall':
                        value = sum(pos_data[:4])
                    else:
                        b_idx = base_to_index.get(base)
                        value = pos_data[b_idx] if b_idx is not None else 0
                    
                    processed_data.append({"pos": idx + 1, "name": name, "val": value})

            # 3. 使用 Pandas 构建热图矩阵
            if not processed_data:
                return [], 0, None

            df_raw = pd.DataFrame(processed_data)
            # 透视表：行是 tRNA 名，列是位置 (1-105)
            df_pivot = df_raw.pivot(index='name', columns='pos', values='val').fillna(0)

            # 确保列覆盖 1-105 (如果数据不全则补0)
            target_cols = list(range(1, 106))
            df_pivot = df_pivot.reindex(columns=target_cols, fill_value=0)

            # 4. 执行层次聚类 (仅针对行进行聚类)
            # 注意：sns.clustermap 是阻塞性计算，在 2026 年大规模并发下建议在 ThreadPool 中运行
            cluster_res = sns.clustermap(data=df_pivot, col_cluster=False, row_cluster=True)
            
            # 提取聚类后的行名顺序
            ordered_rownames = cluster_res.data2d.index.tolist()
            
            # 关闭绘图对象释放内存
            
            plt.close()

            return ordered_rownames, len(ordered_rownames), None
            
        except Exception as e:
            print(f"[CLUSTER ERROR] {e}")
            return [], 0, e

    @staticmethod
    async def get_heatmap_data(db: AsyncSession, dataset: str, base: str, gap: str):
        """
        重构原 Flask: /get-heatmap/<dataset>/<base>/<gap>
        解析特定数据集的修饰分布点位数据
        """
        try:
            # 1. 异步查询数据集下所有记录
            stmt = select(Entity).where(Entity.dataset == dataset)
            result = await db.execute(stmt)
            entities = result.scalars().all()

            base_to_index = {"A": 0, "C": 1, "G": 2, "T": 3, "U": 3}
            result_list = []

            for row in entities:
                # 统一名称格式
                name = row.name.replace("_", "-")
                
                # 选择数据源字段 (gap vs nogap)
                raw_json = row.per_mismatch_ng if gap == 'nogap' else row.per_mismatch
                if not raw_json:
                    continue
                
                try:
                    per_mismatch_list = json.loads(raw_json)
                except (json.JSONDecodeError, TypeError):
                    continue

                for pos_index, position_data in enumerate(per_mismatch_list):
                    # 计算点位数值
                    if base == 'Overall':
                        # 前 4 位求和 (A, C, G, U/T)
                        value = sum(position_data[:4])
                    else:
                        idx = base_to_index.get(base)
                        value = position_data[idx] if idx is not None else 0
                    
                    # 保持原格式: [位置索引, tRNA名称, 数值]
                    result_list.append([pos_index, name, value])

            return result_list, len(result_list), None
        except Exception as e:
            print(f"[DB ERROR] In get_heatmap_data: {e}")
            return [], 0, e


    @staticmethod
    async def get_all_snp_data(db: AsyncSession, limit: int = 100, offset: int = 0):
        """重构原 Flask: /get-snp (SNP 变异位点数据)"""
        cache_key = f"cache:snp_data:l{limit}:o{offset}"
        redis = redis_manager.client

        if redis:
            try:
                cached = await redis.get(cache_key)
                if cached:
                    data = json.loads(cached)
                    return [SNP(**item) for item in data["items"]], data["total_count"], None
            except Exception as e:
                print(f"[REDIS ERROR] {e}")

        try:
            # 1. 统计总数
            count_stmt = select(func.count()).select_from(SNP)
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 2. 分页查询
            stmt = select(SNP).limit(limit).offset(offset)
            result = await db.execute(stmt)
            entries = result.scalars().all()

            # 3. 异步回写缓存 (1小时过期)
            if redis and entries:
                data_to_cache = {
                    "items": [{c.key: getattr(e, c.key) for c in inspect(e).mapper.column_attrs} for e in entries],
                    "total_count": total_count
                }
                await redis.setex(cache_key, 3600, json.dumps(data_to_cache))
            
            return entries, total_count, None
        except Exception as e:
            return [], 0, e

    @staticmethod
    async def get_related_publication_data(db: AsyncSession, enz_name: str, limit: int = 10, offset: int = 0):
        """
        三表联合查询：Enzyme -> EnzymePublication -> Publication
        针对 80+ 字段表，限制默认 limit 为 10，防止内存崩溃
        """
        try:
            # 1. 基础 JOIN 语句
            # stmt = (
            #     select(Publication, EnzymePublication)
            #     .join(EnzymePublication, EnzymePublication.PMID == Publication.accession)
            #     .join(Enzyme, Enzyme.enz_name == EnzymePublication.enzyme_name)
            #     .where(Enzyme.enz_name == enz_name)
            # )
            stmt = (
                select(Publication, EnzymePublication)
                .join(EnzymePublication, EnzymePublication.PMID == Publication.accession)
                # 哪怕不 JOIN Enzyme 表，通过关联表过滤也是一样的，而且更安全
                .where(EnzymePublication.enzyme_name == enz_name) 
            )

            # 2. 统计符合条件的总文献数
            count_stmt = select(func.count()).select_from(stmt.subquery())
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 3. 分页执行
            result = await db.execute(stmt.limit(limit).offset(offset))
            rows = result.all() # 返回 [(Publication, EnzymePublication), ...]

            return rows, total_count, None
        except Exception as e:
            print(f"[DB ERROR] Related Publication: {e}")
            return [], 0, e


    @staticmethod
    async def get_dataset_publications_data(db: AsyncSession, name: str, limit: int = 10, offset: int = 0):
        """
        重构原三表联合查询：
        根据数据集名称 (dataset name) 查找其关联的所有 publication 详情
        """
        try:
            # 1. 构建查询 (Publication JOIN DatasetPublication)
            stmt = (
                select(Publication, DatasetPublication)
                .join(DatasetPublication, DatasetPublication.PMID == Publication.accession)
                .where(DatasetPublication.name == name)
            )

            # 2. 统计总数
            count_stmt = select(func.count()).select_from(stmt.subquery())
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 3. 分页获取数据 (限制单次 10 条以保护内存)
            result = await db.execute(stmt.limit(limit).offset(offset))
            rows = result.all() # 返回 [(Publication, DatasetPublication), ...]

            return rows, total_count, None
        except Exception as e:
            print(f"[DB ERROR] Dataset Publication: {e}")
            return [], 0, e
        

    @staticmethod
    async def get_rmp_data(db: AsyncSession, symbol: str, limit: int = 100, offset: int = 0):
        """
        重构原 Flask: /get-rmp/<name>
        根据基因符号 (symbol) 查询表达数据
        """
        try:
            # 1. 构建查询
            stmt = select(RMP).where(RMP.symbol == symbol)

            # 2. 统计总数
            count_stmt = select(func.count()).select_from(stmt.subquery())
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 3. 分页获取数据
            result = await db.execute(stmt.limit(limit).offset(offset))
            entities = result.scalars().all()

            return entities, total_count, None
        except Exception as e:
            print(f"[DB ERROR] In get_rmp_data: {e}")
            return [], 0, e


    @staticmethod
    async def get_hg38_mm39_sce_reference_logic(
        db: AsyncSession, 
        model_class: Any, 
        species_label: str, 
        name: str
    ) -> Tuple[List[dict], Optional[Exception]]:
        """
        通用逻辑：查询参考表并 LEFT JOIN modomics 获取修饰序列
        """
        try:

            from sqlalchemy import or_

            # 💡 物理对齐：确保能同时抓到下划线名和横杠名
            stmt = (
                select(model_class, Modomics.modified_sequence)
                .join(
                    Modomics,
                    (func.replace(model_class.name, '_', '-') == Modomics.name) &
                    (Modomics.species == species_label),
                    isouter=True
                )
                .where(
                    or_(
                        model_class.name == name,
                        model_class.raw_name == name,
                        model_class.name == name.replace("-", "_"), # 处理横杠转下划线
                        model_class.raw_name == name.replace("_", "-") # 处理下划线转横杠
                    )
                )
            )

            result = await db.execute(stmt)
            rows = result.all() # 返回格式: [(Model实例, modified_sequence), ...]

            # 2. 动态序列化处理
            final_results = []
            mapper = inspect(model_class).mapper
            
            for ref_obj, mod_seq in rows:
                # 使用 attr.key (Python 属性名) 提取数据
                data = {attr.key: getattr(ref_obj, attr.key) for attr in mapper.column_attrs}
                
                # 还原原 Flask 逻辑：将返回结果中的 name 替换为连字符
                if data.get("name"):
                    data["name"] = data["name"].replace("_", "-")
                
                # 填充关联的修饰序列
                data["modified_sequence"] = mod_seq if mod_seq else ""
                final_results.append(data)

            return final_results, None
        except Exception as e:
            print(f"[DB ERROR] Reference Join Failed: {e}")
            return [], e
        

    @staticmethod
    async def get_trna_view_data(db: AsyncSession, dataset: str, name: str):
        """
        重构原 Flask: /get-trna-view/<dataset>/<name>
        根据数据集和 tRNA 名称获取视图详情
        """
        try:
            stmt = select(Entity).where(
                Entity.dataset == dataset,
                Entity.name == name
            )
            result = await db.execute(stmt)
            entities = result.scalars().all()
            return entities, len(entities), None
        except Exception as e:
            return [], 0, e
        

    @staticmethod
    async def get_trna_de_data(db: AsyncSession, project: str, limit: int = 100, offset: int = 0):
        """
        重构原 Flask: /get-trna-de/<project>
        按项目名称查询 tRNA 差异表达分析结果
        """
        try:
            # 1. 构建查询
            stmt = select(TrnaDE).where(TrnaDE.project == project)

            # 2. 统计总数
            count_stmt = select(func.count()).select_from(stmt.subquery())
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 3. 分页执行
            result = await db.execute(stmt.limit(limit).offset(offset))
            entities = result.scalars().all()

            return entities, total_count, None
        except Exception as e:
            print(f"[DB ERROR] In get_trna_de_data: {e}")
            return [], 0, e


    @staticmethod
    async def get_rmp_de_data(db: AsyncSession, project: str, limit: int = 100, offset: int = 0):
        """
        重构原 Flask: /get-rmp-de/<project>
        按项目查询 RMP 差异表达分析数据
        """
        try:
            # 1. 构建基础查询
            stmt = select(RmpDE).where(RmpDE.project == project)

            # 2. 统计总数 (用于分页)
            count_stmt = select(func.count()).select_from(stmt.subquery())
            total_count = (await db.execute(count_stmt)).scalar() or 0

            # 3. 分页执行
            result = await db.execute(stmt.limit(limit).offset(offset))
            entities = result.scalars().all()

            return entities, total_count, None
        except Exception as e:
            print(f"[DB ERROR] In get_rmp_de_data: {e}")
            return [], 0, e
        

    @staticmethod
    async def process_csv_upload(file: UploadFile, save_to_disk: bool = True):
        try:
            # 1. 获取文件名，如果为空则给定默认名
            # 这样可以确保 safe_filename 永远是 str，消除类型报错
            original_name = file.filename if file.filename else "unknown_file.csv"
            
            # 2. 读取内容
            content = await file.read()
            
            # 3. 使用 Pandas 解析
            df = pd.read_csv(io.BytesIO(content))
            data_dict = df.to_dict(orient='records')

            # 4. 异步保存
            if save_to_disk:
                upload_dir = UPLOAD_DIR
                upload_dir.mkdir(exist_ok=True)
                
                # 使用刚才处理好的 safe_filename
                file_ext = Path(original_name).suffix or ".csv"
                save_path = upload_dir / f"{uuid.uuid4()}{file_ext}"
                
                async with aiofiles.open(save_path, "wb") as f:
                    await f.write(content)

            return data_dict, None
        except Exception as e:
            return None, e
        

    # 交集 并集 A-B B-A
    @staticmethod
    def _calculate_metrics(item: Any) -> dict:
        """从字符串类型的字段中安全提取并计算"""
        def safe_int(key: str) -> int:
            # 兼容处理：获取值 -> 去除空格 -> 转为 int (默认为0)
            val = getattr(item, key, "0") if not isinstance(item, dict) else item.get(key, "0")
            try:
                return int(str(val).strip()) if val else 0
            except:
                return 0

        a = safe_int('A')
        c = safe_int('C')
        g = safe_int('G')
        t = safe_int('T')
        cov = safe_int('cov') + 1 # 防止除以0
        
        mismatch = (a + c + g + t) / cov
        
        return {
            "A_ratio": round(a / cov, 4),
            "C_ratio": round(c / cov, 4),
            "G_ratio": round(g / cov, 4),
            "T_ratio": round(t / cov, 4),
            "total_mismatch": round(mismatch, 4)
        }

    @staticmethod
    async def process_analysis_logic(
        data_list: Iterable[Any],
        dataset_a: str, 
        dataset_b: str, 
        mode: str,
        threshold: float = 0.15  # 👈 增加阈值参数，默认0.15
    ) -> list[dict]:
        map_a: dict[str, dict] = {}
        map_b: dict[str, dict] = {}
        sig_a: set[str] = set()
        sig_b: set[str] = set()

        # 预处理传入的 dataset 名称，防止空格干扰
        ds_a_target = dataset_a.strip().strip('"')
        ds_b_target = dataset_b.strip().strip('"')

        for item in data_list:
            # 兼容处理 pid 和 ds，并去除可能的引号/空格
            raw_pid = getattr(item, 'position_id', None) or item.get('position_id')
            raw_ds = getattr(item, 'dataset', None) or item.get('dataset')
            
            if raw_pid is None or raw_ds is None: 
                continue
            
            pid = str(raw_pid).strip().strip('"')
            ds = str(raw_ds).strip().strip('"')
            
            metrics = DatasetService._calculate_metrics(item)
            
            # 严格匹配调试打印（可选）
            # print(f"Comparing: '{ds}' with '{ds_a_target}' or '{ds_b_target}'")

            if ds == ds_a_target:
                map_a[pid] = metrics
                if metrics["total_mismatch"] > threshold: 
                    sig_a.add(pid)
            elif ds == ds_b_target:
                map_b[pid] = metrics
                if metrics["total_mismatch"] > threshold: 
                    sig_b.add(pid)

        # 集合运算逻辑 (不变)
        if mode == "intersection": target_ids = sig_a & sig_b
        elif mode == "union": target_ids = sig_a | sig_b
        elif mode == "A-B": target_ids = sig_a - sig_b
        elif mode == "B-A": target_ids = sig_b - sig_a
        else: target_ids = sig_a & sig_b

        results = []
        # 如果你想看并集（无论是否超过阈值），这里可以改为 sig_a | sig_b 的变体
        # 但遵循老代码逻辑，我们只处理 target_ids
        for pid in target_ids:
            ma = map_a.get(pid, {"A_ratio":0,"C_ratio":0,"G_ratio":0,"T_ratio":0,"total_mismatch":0})
            mb = map_b.get(pid, {"A_ratio":0,"C_ratio":0,"G_ratio":0,"T_ratio":0,"total_mismatch":0})
            results.append({
                "position_id": pid,
                "resA_A": ma["A_ratio"], "resA_C": ma["C_ratio"], 
                "resA_G": ma["G_ratio"], "resA_T": ma["T_ratio"], 
                "resA_total": ma["total_mismatch"],
                "resB_A": mb["A_ratio"], "resB_C": mb["C_ratio"], 
                "resB_G": mb["G_ratio"], "resB_T": mb["T_ratio"], 
                "resB_total": mb["total_mismatch"],
            })
        return results

    @staticmethod
    async def get_db_analysis(db: AsyncSession, dataset_a: str, dataset_b: str, mode: str):
        stmt = select(PositionNew).where(PositionNew.dataset.in_([dataset_a, dataset_b]))
        result = await db.execute(stmt)
        # scalars().all() 返回 Sequence[PositionNew]
        rows = result.scalars().all() 
        return await DatasetService.process_analysis_logic(rows, dataset_a, dataset_b, mode)
    
    @staticmethod
    async def get_custom_csv_analysis(file_content: bytes, mode: str):
        results, _, _ = await DatasetService.get_custom_csv_analysis_with_meta(file_content, mode)
        return results

    @staticmethod
    async def get_custom_csv_analysis_with_meta(file_content: bytes, mode: str):
        # 1. 读取并清洗数据
        df = pd.read_csv(io.BytesIO(file_content))
        # 统一去除列名和字符值的首尾空格，防止 " dataset" 这种情况
        df.columns = [c.strip() for c in df.columns]
        df = df.fillna(0)
        
        # 2. 获取数据集中真实的 Dataset 名称
        unique_datasets = df['dataset'].unique().tolist()
        
        if len(unique_datasets) < 2:
            print(f"[Warn] CSV 包含的数据集不足2个: {unique_datasets}")
            return []
            
        # 关键修复：直接取 CSV 中存在的两个名字
        # 样例图中是 "hydro_HSA_HEK293T" 和 "DM_HSA_HEK293T"
        ds_a = str(unique_datasets[0]).strip()
        ds_b = str(unique_datasets[1]).strip()
        
        # 3. 转换为字典列表
        records = df.to_dict('records')
        
        # 4. 调用核心计算逻辑
        results = await DatasetService.process_analysis_logic(records, ds_a, ds_b, mode, threshold=0.0001)
        return results, ds_a, ds_b

    @staticmethod
    async def get_pseudo_peak_data(db: AsyncSession, name: str):
        # 1. 异步查询两个固定数据集 (GSM1403091 为实验组, GSM1403085 为对照组)
        # 注意：老代码中 name 里的 '-' 替换成了 '_'
        clean_name = name.replace("-", "_")
        
        stmt_p = select(Entity).where(Entity.name == clean_name, Entity.dataset == 'Pseudo_SCE_115~130_short')
        stmt_m = select(Entity).where(Entity.name == clean_name, Entity.dataset == 'Pseudo_SCE_130~145_short')
        
        res_p = (await db.execute(stmt_p)).scalar_one_or_none()
        res_m = (await db.execute(stmt_m)).scalar_one_or_none()

        if not res_p or not res_m:
            return None, "One or both datasets not found"

        # 2. 数据解析与准备
        try:
            # 兼容处理 counts (如果是 JSON 字符串则解析，否则直接转 int)
            p_counts = int(json.loads(res_p.counts)) + 1 if isinstance(res_p.counts, str) else int(res_p.counts) + 1
            m_counts = int(json.loads(res_m.counts)) + 1 if isinstance(res_m.counts, str) else int(res_m.counts) + 1
            
            p_cov = np.array(json.loads(res_p.cov_ng), dtype=float)
            m_cov = np.array(json.loads(res_m.cov_ng), dtype=float) * (p_counts / m_counts)
        except Exception as e:
            return None, f"Data parsing error: {str(e)}"

        # 3. 计算 Stop 信号 (一阶差分) 并截断负值
        p_stop = np.maximum(np.diff(p_cov), 0)
        m_stop = np.maximum(np.diff(m_cov), 0)

        # 4. 滑动窗口背景计算 (使用 NumPy 的卷积操作代替老代码的 for 循环)
        ws = 10
        window_size = ws * 2
        # 定义一个全 1 的卷积核，计算滑动窗口和
        kernel = np.ones(window_size)
        
        # 使用 mode='same' 保持长度一致
        wr_p_all = np.convolve(p_stop, kernel, mode='same') - p_stop
        wr_m_all = np.convolve(m_stop, kernel, mode='same') - m_stop
        
        background_sum = wr_p_all + wr_m_all
        # 处理背景为 0 的情况，防止除零错误
        background_sum[background_sum == 0] = 1.0

        # 5. 计算 Peak 得分序列
        peak_scores = ws * (p_stop - m_stop) / background_sum

        result_dict =  {
            "peak": peak_scores.tolist(),
            "ws": int(ws),
            "ratio": float(p_counts / m_counts)
        }
        return result_dict, None

    @staticmethod
    async def run_pseudo_pipeline(uuid: str) -> Tuple[bool, str]:
        """
        异步后台执行 Snakemake 流程
        """
        # 建议使用绝对路径，避免相对路径 ../../../ 带来的定位困扰
        base_dir = PSEUDO_BASE_DIR
        base_dir.mkdir(parents=True, exist_ok=True)
        work_dir = base_dir / uuid
        
        # 构造执行命令
        # 1. 进入工作目录 2. 解压 3. 激活环境 4. 执行 snakemake
        cmd = (
            f"cd {base_dir} && "
            f"gunzip -f ./{uuid}/{uuid}.sra.gz && "
            f"snakemake --cores 2 -s SnakemakeFile_Pseudo_se {uuid}/result/table.csv"
        )

        try:
            # 启动异步子进程
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                executable="/bin/bash"
            )

            # 等待任务结束并捕获流
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                log_msg = stdout.decode().strip()
                return True, log_msg
            else:
                error_msg = stderr.decode().strip()
                return False, error_msg

        except Exception as e:
            return False, f"System Error: {str(e)}"

    @staticmethod
    async def save_and_prepare(file: UploadFile, uuid: str):
        """保存并重命名 SRA 文件"""
        target_dir = PSEUDO_BASE_DIR / uuid
        target_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = target_dir / f"{uuid}.sra.gz"
        
        # 异步读取上传内容并保存
        with open(file_path, "wb") as buffer:
            # 对于大文件，建议使用 chunk 读取
            while content := await file.read(1024 * 1024): # 1MB chunks
                buffer.write(content)
        return str(file_path)



# 2. 核心改动说明
# 数据格式统一：为了能存入 Redis，Service 不再返回 SQLAlchemy 模型对象，而是返回 list[dict]。
# 二级缓存架构：
# modmap:{species}：粒度粗，复用率高（多数据集共享）。
# view:{dataset}：粒度细，直接返回结果，性能最强。
# 序列化处理：使用 inspect(e).mapper.column_attrs 动态获取模型字段并转为字典，解决了 SQLAlchemy 对象无法直接 JSON 序列化的问题。
