from typing import Dict, List

from sqlalchemy.orm import Session

from app.models.user import Question


class QuestionRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_for_session(self, session_id: str) -> List[Question]:
        return self.db.query(Question).filter(
            Question.session_id == session_id,
        ).order_by(Question.order).all()

    def count_for_session(self, session_id: str) -> int:
        return self.db.query(Question).filter(Question.session_id == session_id).count()

    def map_for_session(self, session_id: str) -> Dict[str, Question]:
        return {q.id: q for q in self.db.query(Question).filter(Question.session_id == session_id).all()}
