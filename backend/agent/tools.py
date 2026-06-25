"""LangChain tools used by the agent nodes.

- faiss_search: existing FAISS vector search exposed as a LangChain tool (RAG).
- web_search:  Tavily web search for role-specific interview questions.

Both are real `@tool` objects; nodes call them via `.invoke({...})`.
web_search degrades gracefully to [] when TAVILY_API_KEY is unset.
"""
import logging
from typing import List

from langchain_core.tools import tool

from app.core.config import settings
from app.services import document_service

logger = logging.getLogger(__name__)

# Tavily client (optional — agent still runs without web search)
try:
    from tavily import TavilyClient
    _tavily = TavilyClient(api_key=settings.TAVILY_API_KEY) if settings.TAVILY_API_KEY else None
except Exception as exc:  # pragma: no cover
    logger.warning(f"[tools] Tavily unavailable: {exc}")
    _tavily = None


@tool
def faiss_search(query: str, document_ids: List[str], top_k: int = 6) -> List[dict]:
    """Search the uploaded resume/JD content for chunks relevant to the query.
    Returns a list of {text, document_id, score}."""
    try:
        return document_service.search_chunks(query, document_ids, top_k=top_k)
    except Exception as exc:
        logger.error(f"[tools] faiss_search failed: {exc}", exc_info=True)
        return []


@tool
def web_search(query: str) -> List[dict]:
    """Search the web (Tavily) for role-specific interview questions.
    Returns a list of {title, content, url}. Empty list if web search is disabled."""
    if not _tavily:
        logger.info("[tools] web_search skipped (no TAVILY_API_KEY)")
        return []
    try:
        resp = _tavily.search(query=query, max_results=5, search_depth="advanced")
        return [
            {"title": r.get("title", ""), "content": r.get("content", ""), "url": r.get("url", "")}
            for r in resp.get("results", [])
        ]
    except Exception as exc:
        logger.error(f"[tools] web_search failed: {exc}", exc_info=True)
        return []


WEB_SEARCH_ENABLED = _tavily is not None
