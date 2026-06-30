from typing import List

from sqlalchemy.orm import Session

from app.models.user import Attempt, AttemptAnswer


class AttemptRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, attempt: Attempt) -> Attempt:
        """Add + flush so attempt.id is available before answers are attached."""
        self.db.add(attempt)
        self.db.flush()
        return attempt

    def add_answer(self, answer: AttemptAnswer) -> None:
        self.db.add(answer)

    def save(self, attempt: Attempt) -> Attempt:
        self.db.commit()
        self.db.refresh(attempt)
        return attempt

    def get_for_user(self, attempt_id: str, user_id: str) -> Attempt | None:
        return self.db.query(Attempt).filter(
            Attempt.id == attempt_id,
            Attempt.user_id == user_id,
        ).first()

    def get(self, attempt_id: str) -> Attempt | None:
        return self.db.query(Attempt).filter(Attempt.id == attempt_id).first()

    def list_for_session(self, session_id: str) -> List[Attempt]:
        return self.db.query(Attempt).filter(
            Attempt.session_id == session_id,
        ).order_by(Attempt.submitted_at.desc()).all()

    def count_for_session_user(self, session_id: str, user_id: str) -> int:
        return self.db.query(Attempt).filter(
            Attempt.session_id == session_id,
            Attempt.user_id == user_id,
        ).count()
