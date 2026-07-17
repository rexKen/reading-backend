"""用户服务"""
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.utils.jwt_utils import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)


class UserService:
    def __init__(self, repo: UserRepository):
        self.repo = repo

    async def register(self, username: str, password: str) -> User:
        if await self.repo.get_by_username(username):
            from fastapi import HTTPException

            raise HTTPException(status_code=400, detail="用户名已存在")
        return await self.repo.create(
            username=username, password_hash=hash_password(password)
        )

    async def login(self, username: str, password: str) -> tuple[User, str, str]:
        user = await self.repo.get_by_username(username)
        if not user or not verify_password(password, user.password_hash):
            from fastapi import HTTPException

            raise HTTPException(status_code=400, detail="用户名或密码错误")
        return user, create_access_token(user.id), create_refresh_token(user.id)

    async def refresh(self, refresh_token: str) -> tuple[User, str, str]:
        from app.utils.jwt_utils import decode_token

        from fastapi import HTTPException

        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="refresh token 无效")
        user_id = int(payload["sub"])
        user = await self.repo.get_by_id(user_id)
        if not user:
            raise HTTPException(status_code=401, detail="用户不存在")
        return user, create_access_token(user.id), create_refresh_token(user.id)
