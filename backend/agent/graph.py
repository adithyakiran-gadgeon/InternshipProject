"""LangGraph interview-question agent.

Flow:
    analyzer → planner → (rag_node ∥ web_node ∥ gap_node) → deduplicator → critic
    critic ──(score ≥ 7 or retries exhausted)──▶ finalizer → END
           └─(score < 7, < 2 retries)──────────▶ planner   (regenerate)
"""
import logging

import mlflow
from langgraph.graph import StateGraph, START, END

from agent.state import InterviewState
from agent.nodes.analyzer import analyzer_node
from agent.nodes.planner import planner_node
from agent.nodes.rag_node import rag_node
from agent.nodes.web_node import web_node
from agent.nodes.gap_node import gap_node
from agent.nodes.deduplicator import deduplicator_node
from agent.nodes.critic import critic_node
from agent.nodes.finalizer import finalizer_node
from app.services.session_service import update_status
from app.models.user import SessionStatus
from app.core.logging_config import session_id_ctx

logger = logging.getLogger(__name__)

CRITIC_PASS_SCORE = 7.0
MAX_CRITIC_RUNS = 3   # initial attempt + up to 2 retries


def _route_after_critic(state: dict) -> str:
    score = state.get("critic_score", 0)
    runs = state.get("retry_count", 0)   # critic increments this each pass
    if score >= CRITIC_PASS_SCORE or runs >= MAX_CRITIC_RUNS:
        return "finalize"
    logger.info(f"[graph] critic score {score} < {CRITIC_PASS_SCORE}, retrying (run {runs})")
    return "retry"


def build_graph():
    g = StateGraph(InterviewState)

    g.add_node("analyzer", analyzer_node)
    g.add_node("planner", planner_node)
    g.add_node("rag_node", rag_node)
    g.add_node("web_node", web_node)
    g.add_node("gap_node", gap_node)
    g.add_node("deduplicator", deduplicator_node)
    g.add_node("critic", critic_node)
    g.add_node("finalizer", finalizer_node)

    g.add_edge(START, "analyzer")
    g.add_edge("analyzer", "planner")

    # fan-out (parallel)
    g.add_edge("planner", "rag_node")
    g.add_edge("planner", "web_node")
    g.add_edge("planner", "gap_node")

    # fan-in — deduplicator waits for all three
    g.add_edge("rag_node", "deduplicator")
    g.add_edge("web_node", "deduplicator")
    g.add_edge("gap_node", "deduplicator")

    g.add_edge("deduplicator", "critic")
    g.add_conditional_edges("critic", _route_after_critic, {
        "retry": "planner",
        "finalize": "finalizer",
    })
    g.add_edge("finalizer", END)

    return g.compile()


# compile once at import (cheap; no network)
_graph = build_graph()


@mlflow.trace(name="interview_agent", span_type="AGENT")
def run_agent(initial_state: dict) -> dict:
    """Synchronous agent run, intended to be called inside a FastAPI BackgroundTask.

    Updates session status on failure; nodes update status as they progress.
    The @mlflow.trace span is the root; langchain autolog nests the graph nodes,
    and groq/anthropic autolog nest the individual LLM calls.
    """
    session_id = initial_state.get("session_id")
    token = session_id_ctx.set(session_id or "-")
    try:
        logger.info(f"[graph] agent run starting (doc_type={initial_state.get('doc_type')}, "
                    f"target_count={initial_state.get('target_count')})")
        result = _graph.invoke(initial_state, config={"recursion_limit": 50})
        return result
    except Exception as exc:
        logger.error(f"[graph] agent run failed for session {session_id}: "
                     f"{type(exc).__name__}: {exc}", exc_info=True)
        update_status(session_id, SessionStatus.error,
                      message="Question generation failed.", error=str(exc))
        return {}
    finally:
        session_id_ctx.reset(token)
