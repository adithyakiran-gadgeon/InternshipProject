"""Shared interview-question generation via Claude structured outputs.

Every generator node (rag/web/gap) calls generate_questions() and then tags the
results with its own `source` (and overrides `question_type` where the spec
requires it: web → web_researched, gap → gap).
"""
import logging
from typing import List

from pydantic import BaseModel, ConfigDict

from app.services.llm import claude_structured

logger = logging.getLogger(__name__)

VALID_TYPES = {"technical", "behavioral", "gap", "web_researched"}
VALID_DIFFICULTY = {"easy", "medium", "hard"}


class GenQuestion(BaseModel):
    # model_answer collides with Pydantic's protected "model_" namespace — allow it
    model_config = ConfigDict(protected_namespaces=())

    question_text: str
    question_type: str   # technical | behavioral
    difficulty: str      # easy | medium | hard
    model_answer: str
    explanation: str


class GenQuestionList(BaseModel):
    questions: List[GenQuestion]


_PROMPT_TEMPLATE = """{instruction}

Generate exactly {count} interview questions. For EACH question return:
- question_text: a clear, specific interview question
- question_type: "technical" or "behavioral"
- difficulty: "easy", "medium", or "hard" (mix them)
- model_answer: a strong, concise reference answer (2-5 sentences)
- explanation: one sentence on what this question assesses

Make the questions realistic and directly relevant. Do not number them."""


def generate_questions(instruction: str, count: int) -> List[dict]:
    if count <= 0:
        return []
    prompt = _PROMPT_TEMPLATE.format(instruction=instruction, count=count)
    try:
        result = claude_structured(prompt, GenQuestionList)
        raw = [q.model_dump() for q in result.questions]
    except Exception as exc:
        logger.error(f"[generation] Claude failed: {type(exc).__name__}: {exc}", exc_info=True)
        return []
    logger.debug(f"[generation] raw Claude output ({len(raw)} items): {raw}")

    cleaned = []
    for q in raw:
        text = (q.get("question_text") or "").strip()
        if not text:
            continue
        qtype = (q.get("question_type") or "technical").strip().lower()
        if qtype not in VALID_TYPES:
            qtype = "technical"
        diff = (q.get("difficulty") or "medium").strip().lower()
        if diff not in VALID_DIFFICULTY:
            diff = "medium"
        cleaned.append({
            "question_text": text,
            "question_type": qtype,
            "difficulty": diff,
            "model_answer": (q.get("model_answer") or "").strip(),
            "explanation": (q.get("explanation") or "").strip(),
        })
    logger.info(f"[generation] produced {len(cleaned)}/{count} questions")
    return cleaned
