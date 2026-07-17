"""认证路由"""
from fastapi import APIRouter, Depends, HTTPException
from starlette.status import HTTP_400_BAD_REQUEST, HTTP_401_UNAUTHORIZED

from app.dependencies import get_user_service
from app.schemas.auth import AuthRequest, RefreshRequest
from app.schemas.auth import UserPublic
from app.schemas.common import Response, TokenResponse
from app.services.user_service import UserService

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=Response[TokenResponse])
async def register(
    body: AuthRequest,
    svc: UserService = Depends(get_user_service),
):
    try:
        user = await svc.register(body.username, body.password)
    except HTTPException:
        raise
    from app.utils.jwt_utils import create_access_token, create_refresh_token

    from app.config import get_settings

    settings = get_settings()
    return Response(
        data=TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
            expires_in=settings.access_token_expire_minutes,
        ),
        msg="注册成功",
    )


@router.post("/login", response_model=Response[TokenResponse])
async def login(
    body: AuthRequest,
    svc: UserService = Depends(get_user_service),
):
    user, access_token, refresh_token = await svc.login(body.username, body.password)
    from app.config import get_settings

    settings = get_settings()
    return Response(
        data=TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.access_token_expire_minutes,
            user=UserPublic.model_validate(user).model_dump(mode="json"),
        ),
        msg="登录成功",
    )


@router.post("/refresh", response_model=Response[TokenResponse])
async def refresh(
    body: RefreshRequest,
    svc: UserService = Depends(get_user_service),
):
    user, access_token, refresh_token = await svc.refresh(body.refresh_token)
    from app.config import get_settings

    settings = get_settings()
    return Response(
        data=TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.access_token_expire_minutes,
        ),
        msg="刷新成功",
    )
