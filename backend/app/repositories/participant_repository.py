from typing import List

from sqlalchemy.orm import Session

from app.models.user import SessionParticipant


class ParticipantRepository:
    def __init__(self, db: Session):
        self.db = db

    def is_participant(self, session_id: str, candidate_id: str) -> bool:
        return self.db.query(SessionParticipant).filter(
            SessionParticipant.session_id == session_id,
            SessionParticipant.candidate_id == candidate_id,
        ).first() is not None

    def get_for_session_candidate(self, session_id: str, candidate_id: str) -> SessionParticipant | None:
        return self.db.query(SessionParticipant).filter(
            SessionParticipant.session_id == session_id,
            SessionParticipant.candidate_id == candidate_id,
        ).first()

    def enroll(self, session_id: str, candidate_id: str, age=None, dob=None, education=None) -> SessionParticipant:
        existing = self.db.query(SessionParticipant).filter(
            SessionParticipant.session_id == session_id,
            SessionParticipant.candidate_id == candidate_id,
        ).first()
        if existing:
            return existing
        p = SessionParticipant(
            session_id=session_id, candidate_id=candidate_id,
            age=age, dob=dob, education=education,
        )
        self.db.add(p)
        self.db.commit()
        self.db.refresh(p)
        return p

    def save(self, participant: SessionParticipant) -> SessionParticipant:
        self.db.commit()
        self.db.refresh(participant)
        return participant

    def list_for_session(self, session_id: str) -> List[SessionParticipant]:
        return self.db.query(SessionParticipant).filter(
            SessionParticipant.session_id == session_id,
        ).all()

    def count_for_session(self, session_id: str) -> int:
        return self.db.query(SessionParticipant).filter(
            SessionParticipant.session_id == session_id,
        ).count()
