import logging
import time
import uuid

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.security import (
    hash_password, verify_password,
    create_access_token, create_refresh_token,
    decode_token, blacklist_token, is_blacklisted,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.schemas import (
    RegisterRequest, LoginRequest, TokenResponse, AuthResponse, RefreshRequest, UserOut,
)


logger = logging.getLogger(__name__)


class AuthController:
    def __init__(self, db: Session):
        self.users = UserRepository(db)

    def register(self, body: RegisterRequest) -> AuthResponse:
        if self.users.get_by_email(body.email):
            logger.warning(f"[auth] register rejected: email already exists {body.email}")
            raise HTTPException(status_code=400, detail="Email already registered")
        user = User(
            id=str(uuid.uuid4()),
            email=body.email,
            full_name=body.full_name,
            hashed_password=hash_password(body.password),
            role=body.role,
        )
        self.users.add(user)
        logger.info(f"[auth] registered {user.role.value} {user.id} ({user.email})")
        return self._auth_response(user)

    def login(self, body: LoginRequest) -> AuthResponse:
        user = self.users.get_active_by_email(body.email)
        if not user or not verify_password(body.password, user.hashed_password):
            logger.warning(f"[auth] failed login for {body.email}")
            raise HTTPException(status_code=401, detail="Invalid credentials")
        logger.info(f"[auth] login ok {user.id}")
        return self._auth_response(user)

    def refresh(self, body: RefreshRequest) -> TokenResponse:
        if is_blacklisted(body.refresh_token):
            raise HTTPException(status_code=401, detail="Token revoked")
        payload = decode_token(body.refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid refresh token")
        user = self.users.get_active_by_id(payload.get("sub"))
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        # rotate: blacklist the old refresh token
        remaining = int(payload["exp"] - time.time())
        if remaining > 0:
            blacklist_token(body.refresh_token, remaining)
        return TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
        )

    def logout(self, body: RefreshRequest) -> None:
        payload = decode_token(body.refresh_token)
        if payload:
            remaining = int(payload.get("exp", 0) - time.time())
            if remaining > 0:
                blacklist_token(body.refresh_token, remaining)

    @staticmethod
    def _auth_response(user: User) -> AuthResponse:
        return AuthResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
            user=UserOut.model_validate(user),
        )
