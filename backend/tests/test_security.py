"""Unit tests for password hashing + JWT (pure, no external services)."""
from app.core import security


def test_password_hash_roundtrip():
    hashed = security.hash_password("password123")
    assert hashed != "password123"
    assert security.verify_password("password123", hashed)
    assert not security.verify_password("wrongpass", hashed)


def test_access_token_roundtrip():
    token = security.create_access_token("user-1")
    payload = security.decode_token(token)
    assert payload["sub"] == "user-1"
    assert payload["type"] == "access"


def test_refresh_token_has_refresh_type():
    token = security.create_refresh_token("user-1")
    assert security.decode_token(token)["type"] == "refresh"


def test_decode_invalid_token_returns_empty():
    assert security.decode_token("not-a-real-token") == {}
