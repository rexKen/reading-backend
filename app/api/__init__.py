"""API 路由聚合"""
from fastapi import APIRouter

from app.api import articles, auth, stats, sync

api_router = APIRouter(prefix="/api")
api_router.include_router(auth.router)
api_router.include_router(articles.router)
api_router.include_router(sync.router)
api_router.include_router(stats.router)
