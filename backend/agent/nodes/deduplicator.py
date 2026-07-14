"""deduplicator node — merges the three question lists and removes near-duplicates.

Exact-text dedup first (cheap), then semantic dedup using the same MiniLM model
used for FAISS: questions with cosine similarity > 0.88 to a kept question are dropped.
"""
import logging
import numpy as np
import mlflow

logger = logging.getLogger(__name__)

SIMILARITY_THRESHOLD = 0.88


def _semantic_dedupe(questions: list) -> list:
    if len(questions) <= 1:
        return questions
    try:
        from app.services.faiss_service import get_embedding_model
        model = get_embedding_model()
        texts = [q["question_text"] for q in questions]
        embs = model.encode(texts, normalize_embeddings=True).astype(np.float32)
    except Exception as exc:
        logger.warning(f"[dedup] semantic dedupe skipped: {exc}")
        return questions

    kept, kept_embs = [], []
    for q, emb in zip(questions, embs):
        if any(float(np.dot(emb, ke)) > SIMILARITY_THRESHOLD for ke in kept_embs):
            continue
        kept.append(q)
        kept_embs.append(emb)
    return kept


@mlflow.trace(name="deduplicator", span_type="CHAIN")
def deduplicator_node(state: dict) -> dict:
    all_q = (
        (state.get("rag_questions") or [])
        + (state.get("web_questions") or [])
        + (state.get("gap_questions") or [])
    )

    # exact-text dedup (normalized)
    seen, unique = set(), []
    for q in all_q:
        key = q["question_text"].strip().lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(q)

    logger.debug(f"[dedup] {len(all_q)} → {len(unique)} after exact-text dedup")
    deduped = _semantic_dedupe(unique)
    for i, q in enumerate(deduped):
        q["order"] = i + 1

    logger.info(f"[dedup] {len(all_q)} → {len(deduped)} after dedup")
    return {"final_questions": deduped}
