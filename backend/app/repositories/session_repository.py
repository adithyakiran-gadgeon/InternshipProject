from typing import List

from sqlalchemy.orm import Session

from app.models.user import InterviewSession, SessionMode


class SessionRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, session: InterviewSession) -> InterviewSession:
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def get_for_user(self, session_id: str, user_id: str) -> InterviewSession | None:
        return self.db.query(InterviewSession).filter(
            InterviewSession.id == session_id,
            InterviewSession.user_id == user_id,
        ).first()

    def list_for_user(self, user_id: str) -> List[InterviewSession]:
        return self.db.query(InterviewSession).filter(
            InterviewSession.user_id == user_id,
        ).order_by(InterviewSession.created_at.desc()).all()

    def list_assessments_for_owner(self, owner_id: str) -> List[InterviewSession]:
        return self.db.query(InterviewSession).filter(
            InterviewSession.user_id == owner_id,
            InterviewSession.mode == SessionMode.assessment,
        ).order_by(InterviewSession.created_at.desc()).all()

    def get_by_share_token(self, token: str) -> InterviewSession | None:
        return self.db.query(InterviewSession).filter(
            InterviewSession.share_token == token,
        ).first()

    def get_by_join_code(self, code: str) -> InterviewSession | None:
        return self.db.query(InterviewSession).filter(
            InterviewSession.join_code == code,
        ).first()

    def get(self, session_id: str) -> InterviewSession | None:
        return self.db.query(InterviewSession).filter(
            InterviewSession.id == session_id,
        ).first()

    def save(self, session: InterviewSession) -> InterviewSession:
        self.db.commit()
        self.db.refresh(session)
        return session
