import json
import asyncio
import duckdb
from redis.asyncio import Redis # 确保安装了 redis>=4.2.0
from datetime import datetime

# 配置
REDIS_CONF = {"host": "localhost", "port": 6379, "db": 0}
DUCKDB_PATH = "app_logs.db"
REDIS_KEY = "llm_training_data"

# 1. 函数定义放在上方，解决“未定义”报错
def init_duckdb():
    con = duckdb.connect(DUCKDB_PATH)
    con.execute("""
        CREATE TABLE IF NOT EXISTS unified_logs (
            event VARCHAR,
            trace_id VARCHAR,
            session_id VARCHAR,
            url VARCHAR,
            latency_ms FLOAT,
            data_count INTEGER,
            status VARCHAR,
            metadata JSON,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    con.close()

async def start_consuming():
    # 初始化表结构
    init_duckdb()
    
    # 建立异步连接
    r = Redis(**REDIS_CONF)
    print(f"[*] 開始監聽 Redis 隊列: {REDIS_KEY}...")
    
    while True:
        logs_to_insert = []
        
        # 批量获取数据 (最多一次拿100条)
        for _ in range(100):
            # 💡 修复：使用 type: ignore 消除 IDE 的 awaitable 误报
            raw_data = await r.rpop(REDIS_KEY) # type: ignore
            
            if not raw_data:
                break
            
            try:
                # 💡 修复：确保解析出的是字符串
                item_str = raw_data.decode('utf-8') if isinstance(raw_data, bytes) else str(raw_data)
                log = json.loads(item_str)
                
                # --- 字段归一化 (Normalization) ---
                # 兼容前端大写 ID 和后端下划线 ID
                trace_id = log.get("trace_id") or log.get("traceId") or "N/A"
                
                # 兼容前端 duration(ms) 和后端 latency_ms
                latency = log.get("latency_ms")
                if latency is None:
                    payload = log.get("payload", {})
                    # 💡 更加穩健的處理方式
                    raw_dur = payload.get("duration", "0")
                    # 移除 'ms' 並處理可能存在的空格
                    dur_val = str(raw_dur).replace("ms", "").strip()
                    try:
                        latency = float(dur_val)
                    except:
                        latency = 0.0
                # 💡 額外保險：如果後端的 latency_ms 也是以字符串形式傳過來的 (比如 '157.82ms')
                if isinstance(latency, str):
                    try:
                        latency = float(latency.replace("ms", "").strip())
                    except:
                        latency = 0.0

                logs_to_insert.append((
                    log.get("event", "unknown"),
                    trace_id,
                    log.get("session_id", "N/A"),
                    log.get("url", "N/A"),
                    float(latency),
                    int(log.get("data_count", 0)),
                    log.get("status", "success"),
                    json.dumps(log.get("metadata") or log.get("payload") or {})
                ))
            except Exception as e:
                print(f"[PARSE ERROR] 解析失败: {e}")

        # 批量写入 DuckDB
        if logs_to_insert:
            con = duckdb.connect(DUCKDB_PATH)
            try:
                con.executemany(
                    "INSERT INTO unified_logs VALUES (?, ?, ?, ?, ?, ?, ?, ?, now())",
                    logs_to_insert
                )
                print(f"[+] 已同步 {len(logs_to_insert)} 條混合日誌到 DuckDB")
            except Exception as e:
                print(f"[DB ERROR] 寫入失敗: {e}")
            finally:
                con.close()

        # 没数据时休息一下，保护 CPU
        await asyncio.sleep(2)

if __name__ == "__main__":
    try:
        asyncio.run(start_consuming())
    except KeyboardInterrupt:
        print("\n[*] 停止同步。")
