"""收藏仓储"""
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.favorite import Favorite


class FavoriteRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_for_user(self, user_id: int) -> list[Favorite]:
        rows = await self.session.execute(
            select(Favorite)
            .where(Favorite.user_id == user_id)
            .order_by(Favorite.created_at.desc())
        )
        return list(rows.scalars().all())

    async def list_updated_since_user(
        self, user_id: int, since
    ) -> list[Favorite]:
        q = select(Favorite).where(Favorite.user_id == user_id)
        if since is not None:
            q = q.where(Favorite.created_at > since)
        rows = await self.session.execute(q)
        return list(rows.scalars().all())

    async def find(
        self, user_id: int, article_id: int
    ) -> Optional[Favorite]:
        result = await self.session.execute(
            select(Favorite).where(
                Favorite.user_id == user_id,
                Favorite.article_id == article_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, fav_id: int) -> Optional[Favorite]:
        result = await self.session.execute(
            select(Favorite).where(Favorite.id == fav_id)
        )
        return result.scalar_one_or_none()

    async def upsert(
        self, user_id: int, payload: dict, client_version: int
    ) -> tuple[Favorite, bool]:
        server_id = payload.get("id")
        if server_id:
            existing = await self.get_by_id(int(server_id))
            if existing:
                if client_version >= existing.version:
                    existing.version = (
                        max(existing.version, client_version) + 1
                    )
                    await self.session.flush()
                    await self.session.refresh(existing)
                    return existing, True
                return existing, False

        article_id = int(payload.get("article_id", 0))
        existing = await self.find(user_id, article_id)
        if existing:
            existing.version = max(existing.version, client_version) + 1
            await self.session.flush()
            await self.session.refresh(existing)
            return existing, True

        row = Favorite(
            user_id=user_id,
            article_id=article_id,
            version=client_version + 1,
        )
        self.session.add(row)
        await self.session.flush()
        await self.session.refresh(row)
        return row, True

    async def delete(self, fav: Favorite) -> None:
        await self.session.delete(fav)
        await self.session.flush()
