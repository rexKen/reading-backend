"""同步路由"""
from fastapi import APIRouter, Depends

from app.dependencies import get_current_user, get_sync_service
from app.models.user import User
from app.schemas.common import Response
from app.schemas.sync import SyncPullRequest, SyncPullResult, SyncPushRequest, SyncPushResult
from app.services.sync_service import SyncService

router = APIRouter(prefix="/sync", tags=["Sync"])


@router.post("/push", response_model=Response[SyncPushResult])
async def sync_push(
    body: SyncPushRequest,
    user: User = Depends(get_current_user),
    svc: SyncService = Depends(get_sync_service),
):
    result = await svc.push(user.id, body.changes)
    return Response(data=result, msg="同步完成")


@router.post("/pull", response_model=Response[SyncPullResult])
async def sync_pull(
    body: SyncPullRequest,
    user: User = Depends(get_current_user),
    svc: SyncService = Depends(get_sync_service),
):
    result = await svc.pull(user.id, body.last_sync_times or {})
    return Response(data=result, msg="拉取完成")
