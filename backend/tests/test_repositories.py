"""Unit tests for the repository layer against in-memory SQLite."""
from app.models.user import (
    User, Document, InterviewSession, Attempt, AttemptAnswer,
    Question, DocType, DocumentStatus, SessionStatus,
    QuestionType, QuestionSource, Difficulty,
)
from app.repositories.user_repository import UserRepository
from app.repositories.session_repository import SessionRepository
from app.repositories.question_repository import QuestionRepository
from app.repositories.attempt_repository import AttemptRepository


def test_user_repo_add_and_lookup(db):
    repo = UserRepository(db)
    u = repo.add(User(email="a@b.com", full_name="A", hashed_password="x"))
    assert repo.get_by_email("a@b.com").id == u.id
    assert repo.get_active_by_id(u.id).email == "a@b.com"
    assert repo.get_by_email("missing@b.com") is None


def test_session_repo_is_user_scoped(db):
    users = UserRepository(db)
    u1 = users.add(User(email="u1@x.com", full_name="U1", hashed_password="x"))
    u2 = users.add(User(email="u2@x.com", full_name="U2", hashed_password="x"))
    sessions = SessionRepository(db)
    s = sessions.add(InterviewSession(user_id=u1.id, status=SessionStatus.uploading))

    assert sessions.get_for_user(s.id, u1.id) is not None
    assert sessions.get_for_user(s.id, u2.id) is None          # cross-user access blocked
    assert len(sessions.list_for_user(u1.id)) == 1
    assert len(sessions.list_for_user(u2.id)) == 0


def test_question_repo_counts_and_orders(db, user):
    session = SessionRepository(db).add(InterviewSession(user_id=user.id, status=SessionStatus.ready))
    for i in (2, 1, 3):  # inserted out of order
        db.add(Question(
            session_id=session.id, order=i, question_text=f"Q{i}",
            question_type=QuestionType.technical, source=QuestionSource.rag,
            difficulty=Difficulty.easy, model_answer="ans",
        ))
    db.commit()
    repo = QuestionRepository(db)
    assert repo.count_for_session(session.id) == 3
    orders = [q.order for q in repo.list_for_session(session.id)]
    assert orders == [1, 2, 3]                                  # returned sorted by order
    assert len(repo.map_for_session(session.id)) == 3


def test_attempt_repo_create_flush_and_answers(db, user):
    session = SessionRepository(db).add(InterviewSession(user_id=user.id, status=SessionStatus.ready))
    repo = AttemptRepository(db)
    attempt = repo.create(Attempt(session_id=session.id, user_id=user.id, total_score=0, max_score=0))
    assert attempt.id is not None                               # flush populated the PK
    repo.add_answer(AttemptAnswer(attempt_id=attempt.id, question_id="q1", user_answer="a", score=8.0, is_correct=True, feedback="ok"))
    attempt.total_score, attempt.max_score = 8.0, 10.0
    repo.save(attempt)

    assert repo.get_for_user(attempt.id, user.id).total_score == 8.0
    assert repo.get_for_user(attempt.id, "someone-else") is None
    assert len(repo.list_for_session(session.id)) == 1
