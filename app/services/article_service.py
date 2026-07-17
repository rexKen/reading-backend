"""文章服务"""
from typing import Optional

from app.models.article import Article
from app.repositories.article_repo import ArticleRepository


class ArticleService:
    def __init__(self, repo: ArticleRepository):
        self.repo = repo

    async def list_paginated(
        self,
        category: Optional[str],
        difficulty: Optional[str],
        keyword: Optional[str],
        page: int,
        page_size: int,
    ) -> tuple[list[Article], int, int, int, int]:
        items, total = await self.repo.list_published(
            category=category,
            difficulty=difficulty,
            keyword=keyword,
            page=page,
            page_size=page_size,
        )
        pages = (total + page_size - 1) // page_size if page_size else 1
        return items, total, page, page_size, pages

    async def get(self, article_id: int) -> Optional[Article]:
        return await self.repo.get(article_id)

    async def get_for_download(self, article_id: int) -> Optional[Article]:
        return await self.repo.get(article_id)
