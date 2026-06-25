"""Grades a candidate's interview answers using Groq.

Each answer is scored 0-10 against the question's model answer. is_correct is
score >= 6. Empty answers short-circuit to 0 without an LLM call.
"""
import logging

import mlflow
from app.services.llm import groq_json

logger = logging.getLogger(__name__)

MAX_PER_QUESTION = 10.0

GRADE_SYSTEM = """You are a strict but fair technical interviewer grading a candidate's answer.
Compare the candidate's answer to the model answer and the question.
Return ONLY a JSON object with these keys:
- "score": integer 0-10 (0 = no/irrelevant answer, 10 = excellent and complete)
- "is_correct": boolean (true if the answer is substantially correct)
- "feedback": one or two sentences of constructive feedback explaining the score

Be objective. Reward correct reasoning and completeness; penalize vagueness, errors, and omissions."""


@mlflow.trace(name="grade_answer", span_type="LLM")
def grade_answer(question_text: str, model_answer: str, user_answer: str) -> dict:
    """Returns {score, max_score, is_correct, feedback}."""
    if not user_answer or not user_answer.strip():
        return {
            "score": 0.0,
            "max_score": MAX_PER_QUESTION,
            "is_correct": False,
            "feedback": "No answer was provided.",
        }

    user_prompt = (
        f"QUESTION:\n{question_text}\n\n"
        f"MODEL ANSWER (reference):\n{model_answer or '(none provided)'}\n\n"
        f"CANDIDATE ANSWER:\n{user_answer}\n\n"
        "Grade the candidate answer now."
    )

    try:
        result = groq_json(GRADE_SYSTEM, user_prompt, temperature=0.2)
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
