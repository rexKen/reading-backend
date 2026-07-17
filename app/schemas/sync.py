"""同步模块 schemas"""
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class SyncChange(BaseModel):
    table: str = Field(..., description="表名：articles/reading_progress/...")
    record_id: int = Field(..., description="客户端本地 id")
    operation: str = Field(..., description="insert/update/delete")
    payload: Dict[str, Any] = Field(default_factory=dict)
    version: int = 1
    updated_at: str = Field(..., description="ISO 格式")


class SyncPushRequest(BaseModel):
    changes: List[SyncChange]


class SyncMergedItem(BaseModel):
    table: str
    record_id: int
    server_id: int
    version: int
    updated_at: Optional[str] = None


class SyncConflictItem(BaseModel):
    table: str
    record_id: int
    server_record: Dict[str, Any]
    version: int


class SyncPushResult(BaseModel):
    success: bool = True
    merged: List[SyncMergedItem] = []
    conflicts: List[SyncConflictItem] = []


class SyncPullRequest(BaseModel):
    """key 为表名，value 为 ISO 时间戳；空值表示拉全量。"""

    last_sync_times: Dict[str, Optional[str]] = Field(default_factory=dict)


class SyncPullResult(BaseModel):
    articles: List[Dict[str, Any]] = []
    reading_progress: List[Dict[str, Any]] = []
    vocabulary: List[Dict[str, Any]] = []
    favorites: List[Dict[str, Any]] = []
    server_time: Optional[str] = None
