"""Unit tests for AuthController (controller + repository, SQLite, no Redis used)."""
import pytest
from fastapi import HTTPException

from app.controllers.auth_controller import AuthController
from app.schemas.schemas import RegisterRequest, LoginRequest


def test_register_then_login(db):
    ctrl = AuthController(db)
    res = ctrl.register(RegisterRequest(email="x@y.com", full_name="X", password="password123"))
    assert res.access_token and res.refresh_token
    assert res.user.email == "x@y.com"

    login = ctrl.login(LoginRequest(email="x@y.com", password="password123"))
    assert login.access_token


def test_register_duplicate_email_rejected(db):
    ctrl = AuthController(db)
    ctrl.register(RegisterRequest(email="dup@y.com", full_name="X", password="password123"))
    with pytest.raises(HTTPException) as exc:
        ctrl.register(RegisterRequest(email="dup@y.com", full_name="Y", password="password123"))
    assert exc.value.status_code == 400


def test_login_wrong_password_401(db):
    ctrl = AuthController(db)
    ctrl.register(RegisterRequest(email="w@y.com", full_name="X", password="password123"))
    with pytest.raises(HTTPException) as exc:
        ctrl.login(LoginRequest(email="w@y.com", password="wrong-password"))
    assert exc.value.status_code == 401


def test_login_unknown_user_401(db):
    with pytest.raises(HTTPException) as exc:
        AuthController(db).login(LoginRequest(email="ghost@y.com", password="password123"))
    assert exc.value.status_code == 401
