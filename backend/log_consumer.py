import json
import time
import duckdb
import asyncio
from redis.asyncio import Redis

# 配置
REDIS_CONF = {"host": "localhost", "port": 6379, "db": 0}
DUCKDB_PATH = "app_logs.db"
REDIS_KEY = "llm_training_data"

# 升级后的 DuckDB 同步逻辑
def init_duckdb():
    con = duckdb.connect(DUCKDB_PATH)
    # 1. 核心表：只存标准主干 + 一个 JSON 桶
    con.execute("""
        CREATE TABLE IF NOT EXISTS unified_logs (
            event VARCHAR,
            trace_id VARCHAR,
            session_id VARCHAR,
            url VARCHAR,
            latency_ms FLOAT,
            data_count INTEGER,
            status VARCHAR,
            metadata JSON,              -- 所有的业务参数全在这里
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # 2. 架构师的小技巧：建立动态视图，让 metadata 里的 key 像普通列一样好查
    # 这样你查数据时：SELECT dataset FROM v_dataset_logs 即可
    con.execute("""
        CREATE VIEW IF NOT EXISTS v_dataset_logs AS 
        SELECT *, 
               CAST(json_extract(metadata, '$.dataset') AS VARCHAR) as dataset,
               CAST(json_extract(metadata, '$.species') AS VARCHAR) as species
        FROM unified_logs WHERE event = 'dataset_query'
    """)
    con.close()

# 批量插入逻辑优化
# ... 前面导入不变 ...

# 修正方案：
async def start_consuming():
    init_duckdb()
    # 确保使用的是 redis.asyncio.Redis
    r = Redis(**REDIS_CONF)
    
    print(f"[*] 开始监听 Redis 队列: {REDIS_KEY}...")
    
    while True:
        logs = []
        # 1. 批量获取数据
        for _ in range(100):
            # 关键修复：显式告诉 IDE 这是异步调用
            raw_data = await r.rpop(REDIS_KEY)  # type: ignore
            if not raw_data:
                break
            
            # raw_data 在异步模式下通常是 bytes，需要 decode
            try:
                # 兼容处理 bytes 或 str
                item_str = raw_data.decode('utf-8') if isinstance(raw_data, bytes) else raw_data
                logs.append(json.loads(item_str)) # type: ignore
            except Exception as e:
                print(f"[JSON ERROR] 解析失败: {e}")
        
        if logs:
            # 2. 只有拿到数据才连接数据库 (这里 con 已确保定义)
            con = duckdb.connect(DUCKDB_PATH) 
            try:
                rows = [
                    (
                        log.get("event", "unknown"),
                        log.get("trace_id", "N/A"),
                        log.get("session_id", "N/A"),
                        log.get("url", "N/A"),
                        float(log.get("latency_ms", 0)),
                        int(log.get("data_count", 0)),
                        log.get("status", "success"),
                        json.dumps(log.get("metadata", {})) # 存入 JSON 桶
                    ) for log in logs
                ]
                # 插入数据，now() 是 DuckDB 内置函数
                con.executemany(
                    "INSERT INTO unified_logs VALUES (?, ?, ?, ?, ?, ?, ?, ?, now())", 
                    rows
                )
                print(f"[+] 已同步 {len(logs)} 条日志到 DuckDB")
            except Exception as e:
                print(f"[INSERT ERROR] 写入失败: {e}")
            finally:
                con.close()

        await asyncio.sleep(5) 

if __name__ == "__main__":
    try:
        asyncio.run(start_consuming())
    except KeyboardInterrupt:
        print("停止同步。")
