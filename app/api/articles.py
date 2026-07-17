"""文章路由"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.dependencies import get_article_service, get_current_user
from app.models.user import User
from app.schemas.article import ArticleOut
from app.schemas.common import ListResponse, Pagination, Response
from app.services.article_service import ArticleService

router = APIRouter(prefix="/articles", tags=["Articles"])


@router.get("", response_model=Response[ListResponse[ArticleOut]])
async def list_articles(
    category: Optional[str] = Query(None),
    difficulty: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    _user: User = Depends(get_current_user),
    svc: ArticleService = Depends(get_article_service),
):
    items, total, p, size, pages = await svc.list_paginated(
        category=category,
        difficulty=difficulty,
        keyword=search,
        page=page,
        page_size=page_size,
    )
    return Response(
        data=ListResponse[ArticleOut](
            items=[ArticleOut.model_validate(a) for a in items],
            pagination=Pagination(total=total, page=p, size=size, pages=pages),
        )
    )


@router.get("/{article_id}", response_model=Response[ArticleOut])
async def get_article(
    article_id: int,
    _user: User = Depends(get_current_user),
    svc: ArticleService = Depends(get_article_service),
):
    art = await svc.get(article_id)
    if not art:
        raise HTTPException(status_code=404, detail="文章不存在")
    return Response(data=ArticleOut.model_validate(art))


@router.post("/{article_id}/download", response_model=Response[ArticleOut])
async def mark_downloaded(
    article_id: int,
    _user: User = Depends(get_current_user),
    svc: ArticleService = Depends(get_article_service),
):
    art = await svc.get_for_download(article_id)
    if not art:
        raise HTTPException(status_code=404, detail="文章不存在")
    return Response(data=ArticleOut.model_validate(art), msg="已标记下载")
