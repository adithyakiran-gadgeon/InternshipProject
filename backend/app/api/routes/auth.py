from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.core.redis_utils import rate_limit_by_ip
from app.controllers.auth_controller import AuthController
from app.models.user import User
from app.schemas.schemas import (
    RegisterRequest, LoginRequest, TokenResponse, AuthResponse, RefreshRequest, UserOut,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse, status_code=201)
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    return AuthController(db).register(body)


@router.post("/login", response_model=AuthResponse,
             dependencies=[Depends(rate_limit_by_ip("login", limit=10, window_seconds=900))])
def login(body: LoginRequest, db: Session = Depends(get_db)):
    return AuthController(db).login(body)


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(body: RefreshRequest, db: Session = Depends(get_db)):
    return AuthController(db).refresh(body)


@router.post("/logout", status_code=204)
def logout(
    body: RefreshRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    AuthController(db).logout(body)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user
