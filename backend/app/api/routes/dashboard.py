from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.deps import get_db, get_current_user
from app.models.user import User, Document, ChatSession, QuestionnaireAttempt
from app.schemas.schemas import DashboardStats

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=DashboardStats)
def get_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    total_docs = db.query(Document).filter(Document.owner_id == current_user.id).count()
    total_sessions = db.query(ChatSession).filter(ChatSession.owner_id == current_user.id).count()
    total_attempts = db.query(QuestionnaireAttempt).filter(QuestionnaireAttempt.user_id == current_user.id).count()

    avg_score_row = db.query(func.avg(QuestionnaireAttempt.score)).filter(
        QuestionnaireAttempt.user_id == current_user.id
    ).scalar()

    return DashboardStats(
        total_documents=total_docs,
        total_sessions=total_sessions,
        total_attempts=total_attempts,
        avg_score=round(float(avg_score_row), 1) if avg_score_row else None,
    )