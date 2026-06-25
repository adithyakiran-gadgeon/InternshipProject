"""Shared state for the interview-question generation graph.

total=False so nodes can return partial updates; every consumer uses .get()
with a default. Parallel branches (rag/web/gap) each write a DISTINCT key, so
no channel reducers are needed.
"""
from typing import List, Literal
from typing_extensions import TypedDict


class InterviewState(TypedDict, total=False):
    # ── inputs (set by the generate endpoint) ──
    session_id: str
    user_id: str
    document_ids: List[str]          # FAISS doc scoping (resume + jd ids)
    document_text: str               # combined parsed text for analysis
    doc_type: Literal["resume", "jd", "both"]
    target_count: int

    # ── analyzer ──
    extracted_info: dict             # {role, level, skills[], tech_stack[], gaps[]}

    # ── planner ──
    planned_counts: dict             # {rag, web, gap}

    # ── generators (parallel, distinct keys) ──
    rag_questions: List[dict]
    web_questions: List[dict]
    gap_questions: List[dict]

    # ── dedup + critic ──
    final_questions: List[dict]
    critic_score: float
    critic_feedback: str
    retry_count: int
