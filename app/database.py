"""
数据库连接与会话管理
"""
import logging
from typing import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base

from app.config import get_settings

logger = logging.getLogger(__name__)

Base = declarative_base()

_engine = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


async def init_database() -> None:
    """初始化数据库、连接池与表结构。"""
    global _engine, _session_factory
    settings = get_settings()

    if settings.auto_create_database:
        await _create_database_if_not_exists(settings.database_url)

    _engine = create_async_engine(
        settings.database_url,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_timeout=settings.db_pool_timeout,
        pool_recycle=3600,
        pool_pre_ping=False,
        echo=settings.debug,
    )

    _session_factory = async_sessionmaker(
        _engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )

    if settings.auto_create_tables:
        await _create_tables()

    logger.info("数据库初始化完成")


async def close_database() -> None:
    global _engine
    if _engine is not None:
        await _engine.dispose()


async def _create_database_if_not_exists(database_url: str) -> None:
    """如果数据库不存在则创建。"""
    if "://" not in database_url:
        return
    protocol, rest = database_url.split("://", 1)
    if "/" not in rest:
        return
    host_part, db_part = rest.rsplit("/", 1)
    db_name = db_part.split("?")[0]
    base_url = f"{protocol}://{host_part}/"
    sync_url = base_url.replace("aiomysql", "pymysql")

    try:
        from sqlalchemy import create_engine

        eng = create_engine(sync_url)
        with eng.connect() as conn:
            conn.execute(
                text(
                    f"CREATE DATABASE IF NOT EXISTS {db_name} "
                    f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            )
            conn.commit()
        eng.dispose()
    except Exception as e:
        logger.error(f"创建数据库失败: {e}")


async def _create_tables() -> None:
    """导入所有 model 后 create_all。"""
    from app.models.article import Article  # noqa: F401
    from app.models.favorite import Favorite  # noqa: F401
    from app.models.reading_progress import ReadingProgress  # noqa: F401
    from app.models.user import User  # noqa: F401
    from app.models.vocabulary import Vocabulary  # noqa: F401

    from sqlalchemy.orm import configure_mappers

    configure_mappers()
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI 依赖：产生 AsyncSession 并自动提交/回滚。"""
    if _session_factory is None:
        raise RuntimeError("数据库未初始化")
    async with _session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
