"""Helpers for updating InterviewSession status from background work / agent nodes.

Each call opens its own SessionLocal so it is safe to use inside background tasks
and LangGraph nodes (which must not share the request-scoped DB session).
"""
import logging
from typing import Optional

from app.core.database import SessionLocal
from app.models.user import InterviewSession, SessionStatus

logger = logging.getLogger(__name__)


def update_status(
    session_id: str,
    status: Optional[SessionStatus] = None,
    message: str = "",
    error: Optional[str] = None,
    critic_score: Optional[float] = None,
    retry_count: Optional[int] = None,
) -> None:
    db = SessionLocal()
    try:
        sess = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
        if not sess:
            logger.error(f"[session] {session_id} not found for status update")
            return
        if status is not None:
            sess.status = status
        if message:
            sess.progress_message = message
        if error is not None:
            sess.error_detail = error
        if critic_score is not None:
            sess.critic_score = critic_score
        if retry_count is not None:
            sess.agent_retry_count = retry_count
        db.commit()
        logger.info(f"[session] {session_id} → status={status} msg={message!r}")
    finally:
        db.close()
