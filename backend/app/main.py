from fastapi import FastAPI, Depends, Request,Response
from strawberry.fastapi import GraphQLRouter
from app.api.v1.api import api_router  # 假设你已经创建了 REST 路由
from app.graphql.schema import schema  # 假设你已经定义了 GraphQL Schema
from app.agent.router import router as agent_router
from app.core.database import get_db
from app.core.database import AsyncSessionLocal
from app.core.redis import redis_manager
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.middleware.base import BaseHTTPMiddleware
import uuid
import time
from app.graphql.context import get_context
import os


class TraceIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # 1. 優先獲取前端傳來的 TraceID
        trace_id = request.headers.get("X-Trace-Id")
        if not trace_id:
            # 如果沒有（比如 API 文檔直接調用），後端生成一個
            trace_id = f"SVR_{uuid.uuid4().hex[:8].upper()}"
        
        # 2. 將 TraceID 存入 request 狀態，方便 Resolver 和 Service 讀取
        request.state.trace_id = trace_id
        
        # 3. 記錄開始時間（用於後端性能監控）
        start_time = time.time()
        
        # 4. 執行後續業務邏輯
        response = await call_next(request)
        
        # 5. 計算耗時並把 TraceID 回傳給前端（方便對賬）
        process_time = (time.time() - start_time) * 1000
        response.headers["X-Trace-Id"] = trace_id
        response.headers["X-Process-Time"] = f"{process_time:.2f}ms"
        
        return response

# 1. 定义生命周期管理器
@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- [Startup] 应用启动时的逻辑 ---
    redis_host = os.getenv("TMODBASE_REDIS_HOST", "127.0.0.1")
    redis_port = int(os.getenv("TMODBASE_REDIS_PORT", "6380"))
    redis_db = int(os.getenv("TMODBASE_REDIS_DB", "0"))
    redis_manager.init_redis(host=redis_host, port=redis_port, db=redis_db)
    print("[REDIS] 异步连接池通过 lifespan 初始化完成")
    
    yield  # 这里是应用运行的分界线
    
    # --- [Shutdown] 应用关闭时的逻辑 ---
    await redis_manager.close()
    print("[REDIS] 连接已通过 lifespan 安全关闭")


# 在 graphql/context.py导入了
# async def get_context(
#     request: Request, 
#     response: Response,
#     db: AsyncSession = Depends(get_db)  # 👈 关键：利用 Depends 注入
# ):
#     """
#     通过 Depends(get_db) 注入 db。
#     FastAPI 会在 GraphQL 请求处理完成后，自动执行 get_db 里的 yield 之后逻辑（即关闭连接）。
#     """
#     return {
#         "request": request,
#         "response": response,
#         "db": db,
#         # 💡 核心修復：在這裡實例化 Loader 並放入 context
#         "publication_loader": PublicationLoader(db)
#     }

# 这个写法没有关闭
# async def get_context(request: Request, response: Response):
#     """
#     手动管理 Session 生命周期。
#     不使用 Depends(get_db)，因为 Depends 在 GraphQL 并发解析时会提前关闭。
#     """
#     # 1. 开启一个独立的异步 Session
#     db = AsyncSessionLocal()
    
#     # 2. 返回 context 给 Resolver 使用
#     # 注意：我们这里不使用 async with，因为我们要把 db “借”给 Resolver
#     return {
#         "request": request,
#         "response": response,
#         "db": db,
#     }

# --- 关键：解决连接释放问题 ---
# 为了防止连接泄漏，我们需要在 GraphQL 执行完后关闭它。
# Strawberry 提供了一个全局的 Schema 扩展或中间件，但最简单的办法是：
# 在 Resolver 逻辑执行完后，依靠 SQLAlchemy 的连接池自动回收。

def create_app() -> FastAPI:
    app = FastAPI(title="TModBase Backend", version="1.0.0", lifespan=lifespan)



    # 1. 挂载 REST API 路由
    # 访问地址类似: http://localhost:8000/api/v1/users
    app.include_router(api_router, prefix="/api/v1")
    app.include_router(agent_router)

    # 2. 挂载 GraphQL 路由
    # 访问地址: http://localhost:8000/graphql (带图形化界面)
    graphql_app = GraphQLRouter(
        schema,
        context_getter=get_context # 必须加这行
    )
    app.include_router(graphql_app, prefix="/graphql")

    @app.get("/")
    async def root():
        return {"message": "Welcome to TModBase FastAPI Backend"}

    return app

app = create_app()
app.add_middleware(TraceIDMiddleware)

# 如果你坚持要保留原来的 main() 用于脚本测试
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)

# uv run uvicorn app.main:app --reload
