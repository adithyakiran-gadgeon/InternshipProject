"""Unit tests for the type-aware grading service (LLM call mocked)."""
from app.services import grading_service


def test_empty_answer_scores_zero_without_llm():
    r = grading_service.grade_answer("Q?", "model answer", "", "technical")
    assert r["score"] == 0.0
    assert r["is_correct"] is False
    assert "No answer" in r["feedback"]


def test_rubric_selection_by_type():
    assert "BEHAVIORAL" in grading_service._rubric("behavioral")
    assert "TECHNICAL" in grading_service._rubric("technical")
    assert "TECHNICAL" in grading_service._rubric("gap")          # gap uses the technical rubric
    assert grading_service._rubric("web_researched") is grading_service.INFER_RUBRIC


def test_score_is_clamped_to_max(monkeypatch):
    monkeypatch.setattr(grading_service, "groq_json",
                        lambda *a, **k: {"score": 99, "is_correct": True, "feedback": "great"})
    r = grading_service.grade_answer("Q?", "model", "an answer", "technical")
    assert r["score"] == 10.0                                     # 99 clamped to MAX_PER_QUESTION
    assert r["is_correct"] is True
    assert r["feedback"] == "great"


def test_negative_score_clamped_to_zero(monkeypatch):
    monkeypatch.setattr(grading_service, "groq_json",
                        lambda *a, **k: {"score": -5, "is_correct": False, "feedback": "bad"})
    r = grading_service.grade_answer("Q?", "model", "an answer", "behavioral")
    assert r["score"] == 0.0


def test_llm_failure_is_handled_gracefully(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("api down")
    monkeypatch.setattr(grading_service, "groq_json", boom)
    r = grading_service.grade_answer("Q?", "model", "an answer", "technical")
    assert r["score"] == 0.0
    assert "Could not grade" in r["feedback"]
