"""Grades a candidate's interview answers using Groq.

Each answer is scored 0-10 against the question's model answer. is_correct is
score >= 6. Empty answers short-circuit to 0 without an LLM call.
"""
import logging

import mlflow
from app.services.llm import groq_json

logger = logging.getLogger(__name__)

MAX_PER_QUESTION = 10.0

GRADE_BASE = """You are an experienced interviewer grading a candidate's answer.
Return ONLY a JSON object with these keys:
- "score": integer 0-10
- "is_correct": boolean
- "feedback": one or two sentences of constructive feedback explaining the score
"""

# Objective questions: correctness matters, length does not.
TECHNICAL_RUBRIC = """This is a TECHNICAL / factual question. Grade on correctness only:
- Reward correct answers REGARDLESS of length — a concise or even ONE-WORD answer that is
  correct earns full marks. Never penalize brevity.
- Use the model answer to judge factual accuracy.
- Penalize only incorrect, missing, or misleading technical content.
- is_correct = true when the core technical content is right."""

# Subjective questions: no single right answer — grade flexibly.
BEHAVIORAL_RUBRIC = """This is a BEHAVIORAL / personal question. There is NO single correct answer.
- The model answer is ONLY ONE possible example — do NOT require the candidate to match it,
  and do NOT lower the score just because their answer differs from it.
- Grade flexibly on: relevance to the question, clarity, and whether they give a concrete,
  specific example (e.g. situation / action / result).
- Be generous: any genuine, on-topic, reasonably structured answer should score well (7-10).
- Give low scores ONLY for empty, off-topic, or content-free answers.
- is_correct = true whenever the answer is relevant and substantive."""

# When the type is ambiguous (e.g. web-researched), let the grader classify first.
INFER_RUBRIC = """First decide if this question is TECHNICAL (objective, has correct answers) or
BEHAVIORAL (open-ended / personal). Then grade accordingly:
- Technical: reward correctness regardless of length; a short correct answer gets full marks.
- Behavioral: grade flexibly on relevance and structure; the model answer is only an example —
  do not require the candidate to match it."""


def _rubric(question_type: str) -> str:
    if question_type == "behavioral":
        return BEHAVIORAL_RUBRIC
    if question_type in ("technical", "gap"):
        return TECHNICAL_RUBRIC
    return INFER_RUBRIC  # web_researched / unknown


@mlflow.trace(name="grade_answer", span_type="LLM")
def grade_answer(question_text: str, model_answer: str, user_answer: str,
                 question_type: str = "technical") -> dict:
    """Returns {score, max_score, is_correct, feedback}. Grading rubric adapts to
    the question type: precise for technical, flexible for behavioral/personal."""
    if not user_answer or not user_answer.strip():
        return {
            "score": 0.0,
            "max_score": MAX_PER_QUESTION,
            "is_correct": False,
            "feedback": "No answer was provided.",
        }

    system = f"{GRADE_BASE}\n{_rubric(question_type)}"
    user_prompt = (
        f"QUESTION:\n{question_text}\n\n"
        f"MODEL ANSWER (reference / example only):\n{model_answer or '(none provided)'}\n\n"
        f"CANDIDATE ANSWER:\n{user_answer}\n\n"
        "Grade the candidate answer now."
    )

    try:
        result = groq_json(system, user_prompt, temperature=0.2)
        score = float(result.get("score", 0))
        score = max(0.0, min(MAX_PER_QUESTION, score))
        return {
            "score": score,
            "max_score": MAX_PER_QUESTION,
            "is_correct": bool(result.get("is_correct", score >= 6)),
            "feedback": (result.get("feedback") or "").strip() or "Graded.",
        }
    except Exception as exc:
        logger.error(f"[grading] failed: {type(exc).__name__}: {exc}", exc_info=True)
        return {
            "score": 0.0,
            "max_score": MAX_PER_QUESTION,
            "is_correct": False,
            "feedback": f"Could not grade automatically ({exc}).",
        }
