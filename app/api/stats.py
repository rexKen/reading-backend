"""统计路由"""
from fastapi import APIRouter, Depends

from app.dependencies import get_current_user, get_stats_service
from app.models.user import User
from app.schemas.common import Response
from app.schemas.stats import StatsOut
from app.services.stats_service import StatsService

router = APIRouter(prefix="/stats", tags=["Stats"])


@router.get("", response_model=Response[StatsOut])
async def get_stats(
    user: User = Depends(get_current_user),
    svc: StatsService = Depends(get_stats_service),
):
    data = await svc.summary(user.id)
    return Response(data=StatsOut(**data))
