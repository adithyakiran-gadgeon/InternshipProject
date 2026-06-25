"""finalizer node — persists the questions to the DB and marks the session ready."""
import logging

import mlflow
from app.core.database import SessionLocal
from app.models.user import (
    Question, QuestionType, QuestionSource, Difficulty, SessionStatus,
)
from app.services.session_service import update_status

logger = logging.getLogger(__name__)


def _enum_or(default, enum_cls, value):
    try:
        return enum_cls(value)
    except (ValueError, KeyError):
        return default


@mlflow.trace(name="finalizer", span_type="CHAIN")
def finalizer_node(state: dict) -> dict:
    session_id = state.get("session_id")
    questions = state.get("final_questions", [])

    db = SessionLocal()
    try:
        # clear any questions from a previous run of this session (retry safety)
        db.query(Question).filter(Question.session_id == session_id).delete()
        for i, q in enumerate(questions):
            db.add(Question(
                session_id=session_id,
                order=q.get("order", i + 1),
                question_text=q["question_text"],
                question_type=_enum_or(QuestionType.technical, QuestionType, q.get("question_type")),
                source=_enum_or(QuestionSource.rag, QuestionSource, q.get("source")),
                difficulty=_enum_or(Difficulty.medium, Difficulty, q.get("difficulty")),
                model_answer=q.get("model_answer", ""),
                explanation=q.get("explanation", ""),
            ))
        db.commit()
    finally:
        db.close()

    update_status(
        session_id, SessionStatus.ready,
        message=f"{len(questions)} interview questions ready.",
        critic_score=state.get("critic_score"),
        retry_count=state.get("retry_count"),
    )
    logger.info(f"[finalizer] saved {len(questions)} questions for session {session_id}")
    # LangGraph requires every node to write at least one channel — re-emit final_questions.
    return {"final_questions": questions}
