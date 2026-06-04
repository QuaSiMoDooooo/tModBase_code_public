# app/graphql/context.py 或 main.py

from fastapi import Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.loaders.publication_loader import PublicationLoader # 💡 確保導入路徑正確

async def get_context(
    request: Request,   # 獲取請求對象（用於埋點）
    response: Response,
    db: AsyncSession = Depends(get_db),      # 獲取數據庫會話

):
    """
    這個函數為每個 GraphQL 請求構造上下文
    """
    return {
        "request": request,
        "response": response,
        "db": db,
        # 💡 核心修復：在這裡註冊 publication_loader
        "publication_loader": PublicationLoader(db) 
    }
