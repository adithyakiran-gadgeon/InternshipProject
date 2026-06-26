"""Unit tests for InterviewController (controller + repos + grading mocked)."""
import app.controllers.interview_controller as ic
from app.controllers.interview_controller import InterviewController
from app.models.user import (
    InterviewSession, Question, SessionStatus,
    QuestionType, QuestionSource, Difficulty,
)
from app.repositories.session_repository import SessionRepository
from app.schemas.schemas import SubmitRequest, AnswerIn


def test_dashboard_empty(db, user):
    out = InterviewController(db, user).dashboard()
    assert out.total_sessions == 0
    assert out.total_attempts == 0
    assert out.sessions == []


def test_submit_grades_persists_and_results(db, user, monkeypatch):
    session = SessionRepository(db).add(InterviewSession(user_id=user.id, status=SessionStatus.ready))
    q = Question(
        session_id=session.id, order=1, question_text="What is FastAPI?",
        question_type=QuestionType.technical, source=QuestionSource.rag,
        difficulty=Difficulty.easy, model_answer="An async Python web framework", explanation="basics",
    )
    db.add(q)
    db.commit()
    db.refresh(q)

    # mock the LLM grader so the test needs no Groq call
    monkeypatch.setattr(ic, "grade_answer",
                        lambda *a, **k: {"score": 8.0, "max_score": 10.0, "is_correct": True, "feedback": "good"})

    ctrl = InterviewController(db, user)
    submitted = ctrl.submit(session.id, SubmitRequest(answers=[AnswerIn(question_id=q.id, user_answer="FastAPI")]))
    assert submitted.attempt_id

    results = ctrl.results(submitted.attempt_id)
    assert results.total_score == 8.0
    assert results.max_score == 10.0
    assert len(results.results) == 1
    assert results.results[0].is_correct is True
    assert results.results[0].model_answer == "An async Python web framework"

    # the attempt now shows up on the dashboard with its score
    dash = ctrl.dashboard()
    assert dash.total_attempts == 1
    assert dash.sessions[0].best_percentage == 80.0


def test_submit_unknown_session_404(db, user):
    import pytest
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc:
        InterviewController(db, user).submit("no-such-session", SubmitRequest(answers=[]))
    assert exc.value.status_code == 404
