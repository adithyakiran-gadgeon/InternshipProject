"""rag_node — generates questions grounded in the uploaded document content (FAISS)."""
import logging

import mlflow
from agent.tools import faiss_search
from agent.generation import generate_questions

logger = logging.getLogger(__name__)


@mlflow.trace(name="rag_node", span_type="CHAIN")
def rag_node(state: dict) -> dict:
    n = state.get("planned_counts", {}).get("rag", 0)
    if n <= 0:
        return {"rag_questions": []}

    info = state.get("extracted_info", {})
    role = info.get("role", "the role")
    level = info.get("level", "")
    skills = info.get("skills", [])

    query = f"{role} {' '.join(skills[:8])} responsibilities key concepts experience"
    logger.debug(f"[rag_node] query={query!r} document_ids={state.get('document_ids', [])}")
    chunks = faiss_search.invoke({
        "query": query,
        "document_ids": state.get("document_ids", []),
        "top_k": 8,
    })
    context = "\n\n".join(c.get("text", "") for c in chunks)[:6000]

    if context.strip():
        instruction = (
            f"Based ONLY on the following resume/JD content, create interview questions "
            f"tailored to a {level} {role} candidate. Ground each question in this content:\n\n{context}"
        )
    else:
        instruction = (
            f"Create interview questions for a {level} {role} candidate with these skills: "
            f"{', '.join(skills) or 'general'}."
        )

    questions = generate_questions(instruction, n)
    for q in questions:
        q["source"] = "rag"   # keep Gemini's technical/behavioral type
    logger.info(f"[rag_node] {len(questions)} questions (chunks={len(chunks)})")
    logger.debug(f"[rag_node] question_texts={[q['question_text'] for q in questions]}")
    return {"rag_questions": questions}
