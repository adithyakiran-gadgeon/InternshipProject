"""Redis-backed concurrency primitives shared across routes/controllers.

Reuses the same Redis instance already used for the JWT blacklist
(app.core.security.redis_client) so these work correctly across multiple
backend replicas — unlike an in-process counter or lock, which would only
apply to whichever replica handled a given request.
"""
import logging
import uuid
from contextlib import contextmanager

from fastapi import Depends, HTTPException, Request

from app.core.security import redis_client
from app.core.deps import get_current_user
from app.models.user import User

logger = logging.getLogger(__name__)


def _enforce(key: str, limit: int, window_seconds: int) -> None:
    """Fixed-window counter via INCR + EXPIRE. If Redis itself is unreachable,
    fail OPEN (log and allow) rather than making the rate limiter a new single
    point of failure for the whole API."""
    try:
        count = redis_client.incr(key)
        if count == 1:
            redis_client.expire(key, window_seconds)
    except Exception as exc:
        logger.warning(f"[rate_limit] Redis unavailable, allowing request through: {exc}")
        return
    if count > limit:
        raise HTTPException(
            status_code=429,
            detail=f"Too many requests — limit is {limit} per {window_seconds // 60 or 1} minute(s). Try again shortly.",
        )


def rate_limit_by_user(key_prefix: str, limit: int, window_seconds: int):
    """FastAPI dependency: `limit` calls per `window_seconds` per authenticated user."""
    def _dep(current_user: User = Depends(get_current_user)):
        _enforce(f"ratelimit:{key_prefix}:user:{current_user.id}", limit, window_seconds)
    return _dep


def rate_limit_by_ip(key_prefix: str, limit: int, window_seconds: int):
    """FastAPI dependency: `limit` calls per `window_seconds` per client IP.
    Used for pre-auth endpoints (e.g. login) where there's no user yet."""
    def _dep(request: Request):
        ip = request.client.host if request.client else "unknown"
        _enforce(f"ratelimit:{key_prefix}:ip:{ip}", limit, window_seconds)
    return _dep


@contextmanager
def redis_lock(key: str, timeout_seconds: int = 60):
    """Best-effort distributed lock via SETNX+EX. Yields True if the lock was
    acquired, False if another request already holds it — callers should treat
    False as 'reject this request' rather than blocking/retrying, since this
    guards short critical sections (e.g. a check-then-act on attempt counts),
    not long-running work.

    If Redis is unreachable, fails OPEN (yields True) so a Redis outage
    degrades to the pre-lock (racy but functional) behavior rather than
    blocking the endpoint entirely."""
    lock_key = f"lock:{key}"
    token = str(uuid.uuid4())
    acquired = False
    try:
        acquired = bool(redis_client.set(lock_key, token, nx=True, ex=timeout_seconds))
    except Exception as exc:
        logger.warning(f"[redis_lock] Redis unavailable, proceeding without lock: {exc}")
        yield True
        return
    try:
        yield acquired
    finally:
        if acquired:
            try:
                if redis_client.get(lock_key) == token:
                    redis_client.delete(lock_key)
            except Exception:
                pass
