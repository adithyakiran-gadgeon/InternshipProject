"""planner node — decides how many questions to draw from each source.

Deterministic heuristic based on doc_type (gap questions only make sense when
both resume + JD are present) and analyzer output. On retry it requests a few
more candidates so the critic has more to work with.
"""
import logging

import mlflow
from app.services.session_service import update_status
from app.models.user import SessionStatus

logger = logging.getLogger(__name__)


@mlflow.trace(name="planner", span_type="CHAIN")
def planner_node(state: dict) -> dict:
    session_id = state.get("session_id")
    update_status(
        session_id, SessionStatus.generating,
        "Generating questions from your document, the web, and gap analysis...",
    )

    doc_type = state.get("doc_type", "resume")
    target = state.get("target_count", 9)
    retry = state.get("retry_count", 0)
    info = state.get("extracted_info", {})
    has_gaps = bool(info.get("gaps")) and doc_type == "both"

    if doc_type == "both" and has_gaps:
        rag = max(2, target // 3)
        web = max(2, target // 3)
        gap = max(2, target - rag - web)
    else:
        rag = max(3, (target + 1) // 2)
        web = max(2, target - rag)
        gap = 0

    # On retry, ask for a couple extra candidates per active bucket
    if retry:
        rag += 1
        web += 1
        if gap:
            gap += 1

    counts = {"rag": rag, "web": web, "gap": gap}
    logger.info(f"[planner] doc_type={doc_type} retry={retry} counts={counts}")
    return {"planned_counts": counts}
