"""gap_node — only runs for 'both' uploads; targets resume↔JD skill gaps."""
import logging

import mlflow
from agent.generation import generate_questions

logger = logging.getLogger(__name__)


@mlflow.trace(name="gap_node", span_type="CHAIN")
def gap_node(state: dict) -> dict:
    n = state.get("planned_counts", {}).get("gap", 0)
    if n <= 0 or state.get("doc_type") != "both":
        return {"gap_questions": []}

    info = state.get("extracted_info", {})
    gaps = info.get("gaps", [])
    if not gaps:
        logger.info("[gap_node] no gaps identified, skipping")
        return {"gap_questions": []}

    role = info.get("role", "the role")
    logger.debug(f"[gap_node] gaps={gaps}")
    instruction = (
        f"The candidate is applying for a {role} role but has these skill GAPS relative to "
        f"the job description: {', '.join(gaps)}. Create probing interview questions that target "
        f"these gap areas to assess whether the candidate can still demonstrate competence."
    )

    questions = generate_questions(instruction, n)
    for q in questions:
        q["source"] = "gap"
        q["question_type"] = "gap"
    logger.info(f"[gap_node] {len(questions)} questions targeting {len(gaps)} gaps")
    return {"gap_questions": questions}
