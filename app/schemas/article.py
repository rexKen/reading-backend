"""文章模块 schemas"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ArticleOut(BaseModel):
    id: int
    title: str
    content: str
    category: str
    difficulty: str
    word_count: int
    is_published: bool
    version: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DownloadRequest(BaseModel):
    """前端通知后端「已下载」时附带上下文（可选）。"""

    note: Optional[str] = None
