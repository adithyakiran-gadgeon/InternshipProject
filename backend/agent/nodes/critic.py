"""critic node — scores the overall question set (1-10). Score < 7 routes back to planner."""
import logging

import mlflow
from app.services.llm import groq_json

logger = logging.getLogger(__name__)

_SYSTEM = """You are a senior interview-panel lead reviewing a proposed set of interview questions.
Judge the set as a whole on: relevance to the role, coverage of the key skills, a sensible
difficulty mix, and absence of redundancy. Return ONLY a JSON object:
- "score": number from 1 to 10 (overall quality)
- "feedback": one or two sentences on the biggest weakness to fix"""


@mlflow.trace(name="critic", span_type="CHAIN")
def critic_node(state: dict) -> dict:
    questions = state.get("final_questions", [])
    retry = state.get("retry_count", 0)

    if not questions:
        return {"critic_score": 0.0, "critic_feedback": "No questions were generated.",
                "retry_count": retry + 1}

    info = state.get("extracted_info", {})
    listing = "\n".join(
        f"{i+1}. [{q.get('source')}/{q.get('difficulty')}] {q['question_text']}"
        for i, q in enumerate(questions)
    )
    user = (
        f"Role: {info.get('role')} ({info.get('level')}). "
        f"Key skills: {', '.join(info.get('skills', [])) or 'n/a'}.\n\n"
        f"Proposed questions ({len(questions)}):\n{listing}\n\nScore this set now."
    )
    logger.debug(f"[critic] scoring listing:\n{listing}")

    try:
        res = groq_json(_SYSTEM, user, temperature=0.2)
        score = float(res.get("score", 0))
        feedback = (res.get("feedback") or "").strip()
    except Exception as exc:
        logger.error(f"[critic] failed, accepting set: {exc}", exc_info=True)
        score, feedback = 7.0, "Critic unavailable; set accepted."

    logger.info(f"[critic] score={score} retry={retry} feedback={feedback!r}")
    return {"critic_score": score, "critic_feedback": feedback, "retry_count": retry + 1}
