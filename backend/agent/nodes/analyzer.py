"""analyzer node — extracts role, level, skills, tech stack, and gaps from the docs."""
import logging

import mlflow
from app.services.llm import groq_json
from app.services.session_service import update_status
from app.models.user import SessionStatus

logger = logging.getLogger(__name__)

_SYSTEM = """You are an expert technical recruiter. Read the candidate's resume and/or job
description and extract structured information. Return ONLY a JSON object with these keys:
- "role": the target job role/title (string)
- "level": seniority level — one of "junior", "mid", "senior", or "unknown"
- "skills": list of the most important skills mentioned (strings, max 12)
- "tech_stack": list of specific technologies/tools/languages (strings, max 12)
- "gaps": list of skills/requirements present in the job description but missing or weak
  in the resume (strings). Empty list if you cannot compare."""


@mlflow.trace(name="analyzer", span_type="CHAIN")
def analyzer_node(state: dict) -> dict:
    session_id = state.get("session_id")
    update_status(session_id, SessionStatus.analyzing, "Analyzing your document(s)...")

    text = (state.get("document_text") or "")[:8000]
    doc_type = state.get("doc_type", "resume")
    user = f"Document type: {doc_type}\n\nContent:\n{text}\n\nExtract the structured info now."

    try:
        info = groq_json(_SYSTEM, user, temperature=0.2)
    except Exception as exc:
        logger.error(f"[analyzer] failed: {exc}", exc_info=True)
        info = {}

    extracted = {
        "role": (info.get("role") or "the role").strip(),
        "level": (info.get("level") or "unknown").strip(),
        "skills": info.get("skills") or [],
        "tech_stack": info.get("tech_stack") or [],
        "gaps": info.get("gaps") or [],
    }
    logger.info(f"[analyzer] role={extracted['role']} level={extracted['level']} "
                f"skills={len(extracted['skills'])} gaps={len(extracted['gaps'])}")
    logger.debug(f"[analyzer] full extracted_info={extracted}")
    return {"extracted_info": extracted}
