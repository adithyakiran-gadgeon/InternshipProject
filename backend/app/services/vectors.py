"""Vector store dispatcher — routes to FAISS (local dev/test) or S3 Vectors (prod)
based on the runtime toggle (runtime_settings.get_vector_store()).

Same interface as each backend so callers (document_service) never branch.
"""
import logging

from app.core.runtime_settings import get_vector_store
from app.services import faiss_service

logger = logging.getLogger(__name__)


def _backend():
    mode = get_vector_store()
    if mode == "s3":
        from app.services import s3_vectors_service
        return s3_vectors_service
    if mode == "chroma":
        from app.services import chroma_service
        return chroma_service
    return faiss_service


def index_chunks(document_id: str, user_id: str, chunks: list) -> int:
    backend = _backend()
    logger.info(f"[vectors] index via {get_vector_store()} for {document_id}")
    return backend.index_chunks(document_id, user_id, chunks)


def search_similar(query: str, document_ids: list, top_k: int = 5) -> list:
    return _backend().search_similar(query, document_ids, top_k=top_k)


def delete_document_vectors(document_id: str) -> None:
    _backend().delete_document_vectors(document_id)
