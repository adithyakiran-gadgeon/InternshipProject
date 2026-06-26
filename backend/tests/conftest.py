"""Shared pytest fixtures.

`db` gives each test an isolated in-memory SQLite database built from the real
SQLAlchemy models — so repository/controller tests run with zero external
services (no CockroachDB, Redis, Groq, Gemini, or vector store).
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
import app.models.user  # noqa: F401  (registers all models on Base.metadata)


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,  # one shared in-memory connection
    )
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)


@pytest.fixture
def user(db):
    """A persisted user for tests that need an owner."""
    from app.models.user import User
    from app.repositories.user_repository import UserRepository
    return UserRepository(db).add(
        User(email="tester@example.com", full_name="Tester", hashed_password="x")
    )
