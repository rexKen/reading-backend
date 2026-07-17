"""阅读进度仓储"""
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.reading_progress import ReadingProgress


class ReadingProgressRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(
        self, user_id: int, article_id: int
    ) -> Optional[ReadingProgress]:
        result = await self.session.execute(
            select(ReadingProgress).where(
                ReadingProgress.user_id == user_id,
                ReadingProgress.article_id == article_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, prog_id: int) -> Optional[ReadingProgress]:
        result = await self.session.execute(
            select(ReadingProgress).where(ReadingProgress.id == prog_id)
        )
        return result.scalar_one_or_none()

    async def list_for_user(self, user_id: int) -> list[ReadingProgress]:
        rows = await self.session.execute(
            select(ReadingProgress)
            .where(ReadingProgress.user_id == user_id)
            .order_by(ReadingProgress.updated_at.desc())
        )
        return list(rows.scalars().all())

    async def list_updated_since_user(
        self, user_id: int, since
    ) -> list[ReadingProgress]:
        q = select(ReadingProgress).where(ReadingProgress.user_id == user_id)
        if since is not None:
            q = q.where(ReadingProgress.updated_at > since)
        q = q.order_by(ReadingProgress.updated_at.desc())
        rows = await self.session.execute(q)
        return list(rows.scalars().all())

    async def upsert(
        self, user_id: int, article_id: int, payload: dict, client_version: int
    ) -> tuple[ReadingProgress, bool]:
        """
        last-write-wins:
        - 不存在 → insert (version=1)
        - 存在 client.version >= server.version → update (version+1)
        - 存在 client.version <  server.version → 返回服务端现有版本（不算 merged/conflict 由上层决定）
        返回: (row, merged_bool)
        """
        existing = await self.get(user_id, article_id)
        if existing is None:
            row = ReadingProgress(
                user_id=user_id,
                article_id=article_id,
                last_position=int(payload.get("last_position", 0)),
                completion_rate=float(payload.get("completion_rate", 0) or 0),
                total_read_time=int(payload.get("total_read_time", 0)),
                is_completed=bool(payload.get("is_completed", False)),
                version=client_version + 1,
            )
            self.session.add(row)
            await self.session.flush()
            await self.session.refresh(row)
            return row, True
        if client_version >= existing.version:
            existing.last_position = int(
                payload.get("last_position", existing.last_position)
            )
            existing.completion_rate = float(
                payload.get("completion_rate", existing.completion_rate)
            )
            existing.total_read_time = int(
                payload.get("total_read_time", existing.total_read_time)
            )
            existing.is_completed = bool(
                payload.get("is_completed", existing.is_completed)
            )
            existing.version = max(existing.version, client_version) + 1
            await self.session.flush()
            await self.session.refresh(existing)
            return existing, True
        # client 落后 → 返回服务端现有（不算冲突也不写入）
        return existing, False
