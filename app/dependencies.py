"""FastAPI 依赖注入工厂"""
from typing import Optional

from fastapi import Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_401_UNAUTHORIZED

from app.database import get_db_session
from app.models.user import User
from app.repositories.article_repo import ArticleRepository
from app.repositories.favorite_repo import FavoriteRepository
from app.repositories.reading_progress_repo import ReadingProgressRepository
from app.repositories.user_repo import UserRepository
from app.repositories.vocabulary_repo import VocabularyRepository
from app.services.article_service import ArticleService
from app.services.stats_service import StatsService
from app.services.sync_service import SyncService
from app.services.user_service import UserService
from app.utils.jwt_utils import decode_token


# ===== Repository =====
async def get_user_repo(session: AsyncSession = Depends(get_db_session)) -> UserRepository:
    return UserRepository(session)


async def get_article_repo(session: AsyncSession = Depends(get_db_session)) -> ArticleRepository:
    return ArticleRepository(session)


async def get_progress_repo(session: AsyncSession = Depends(get_db_session)) -> ReadingProgressRepository:
    return ReadingProgressRepository(session)


async def get_vocab_repo(session: AsyncSession = Depends(get_db_session)) -> VocabularyRepository:
    return VocabularyRepository(session)


async def get_favorite_repo(session: AsyncSession = Depends(get_db_session)) -> FavoriteRepository:
    return FavoriteRepository(session)


# ===== Service =====
async def get_user_service(
    repo: UserRepository = Depends(get_user_repo),
) -> UserService:
    return UserService(repo)


async def get_article_service(
    repo: ArticleRepository = Depends(get_article_repo),
) -> ArticleService:
    return ArticleService(repo)


async def get_sync_service(session: AsyncSession = Depends(get_db_session)) -> SyncService:
    return SyncService(session)


async def get_stats_service(session: AsyncSession = Depends(get_db_session)) -> StatsService:
    return StatsService(session)


# ===== 当前用户（JWT） =====
async def get_current_user(
    authorization: Optional[str] = Header(None, alias="Authorization"),
    repo: UserRepository = Depends(get_user_repo),
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=HTTP_401_UNAUTHORIZED,
            detail={"status": 401, "msg": "未授权"},
        )
    token = authorization.removeprefix("Bearer ").strip()
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(
            status_code=HTTP_401_UNAUTHORIZED,
            detail={"status": 401, "msg": "token 无效或过期"},
        )
    user_id = int(payload["sub"])
    user = await repo.get_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=HTTP_401_UNAUTHORIZED, detail={"status": 401, "msg": "用户不存在"}
        )
    return user
