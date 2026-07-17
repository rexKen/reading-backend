"""通用响应/分页模型"""
from typing import Any, Generic, List, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Response(BaseModel, Generic[T]):
    """统一响应包裹。"""

    status: int = 200
    msg: str = "success"
    data: Optional[T] = None


class Pagination(BaseModel):
    total: int
    page: int
    size: int
    pages: int


class ListResponse(BaseModel, Generic[T]):
    items: List[T]
    pagination: Pagination


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = 10080
    user: Optional[Any] = None
