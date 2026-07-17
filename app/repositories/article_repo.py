"""文章仓储"""
from datetime import datetime
from typing import Optional

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.article import Article


class ArticleRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_published(
        self,
        category: Optional[str] = None,
        difficulty: Optional[str] = None,
        keyword: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Article], int]:
        conditions = [Article.is_published.is_(True)]
        if category:
            conditions.append(Article.category == category)
        if difficulty:
            conditions.append(Article.difficulty == difficulty)
        if keyword:
            conditions.append(Article.title.like(f"%{keyword}%"))

        # 总数
        from sqlalchemy import func as sa_func

        total_q = select(sa_func.count(Article.id)).where(and_(*conditions))
        total = (await self.session.execute(total_q)).scalar_one()

        offset = (page - 1) * page_size
        q = (
            select(Article)
            .where(and_(*conditions))
            .order_by(Article.updated_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        rows = (await self.session.execute(q)).scalars().all()
        return list(rows), int(total or 0)

    async def get(self, article_id: int) -> Optional[Article]:
        result = await self.session.execute(
            select(Article).where(Article.id == article_id)
        )
        return result.scalar_one_or_none()

    async def get_updated_since(
        self, since: Optional[datetime]
    ) -> list[Article]:
        q = select(Article).order_by(Article.updated_at.desc())
        if since is not None:
            q = q.where(Article.updated_at > since)
        rows = (await self.session.execute(q)).scalars().all()
        return list(rows)

    async def create(self, data: dict) -> Article:
        article = Article(**data)
        self.session.add(article)
        await self.session.flush()
        await self.session.refresh(article)
        return article

    async def upsert(self, data: dict) -> Article:
        """last-write-wins 同步用：按 id 找；存在则按 version 更新。"""

        article_id = data.get("id")
        existing = article_id is not None and await self.get(article_id)
        if existing:
            client_version = data.get("version", 1)
            if client_version >= existing.version:
                for k, v in data.items():
                    if k == "id":
                        continue
                    if hasattr(existing, k):
                        setattr(existing, k, v)
                existing.version = client_version + 1
                await self.session.flush()
                await self.session.refresh(existing)
                return existing
            return existing
        return await self.create(data)
