"""ChromaDB backend — self-hosted vector store, accessed over its REST API.

IMPORTANT: we deliberately do NOT install the `chromadb` (or `chromadb-client`)
Python package. Every Chroma python package chains to opentelemetry-proto →
protobuf>=5, which conflicts with google-generativeai (Gemini) that pins
protobuf<5. So Chroma runs as a separate container and we talk to it via its
REST v2 API using httpx (already a dependency) — fully dependency-isolated.

Uses the same MiniLM embeddings as the other backends. Collection uses cosine
space; Chroma returns cosine *distance*, mapped to score = 1 - dist.
"""
import logging
from typing import List, Dict

import httpx

from app.core.config import settings
from app.services.faiss_service import get_embedding_model

logger = logging.getLogger(__name__)

_TENANT = "default_tenant"
_DATABASE = "default_database"

_collection_id = None


def _base() -> str:
    if not settings.CHROMA_HOST:
        raise RuntimeError("CHROMA_HOST is not configured (Chroma runs as a separate service)")
    return f"http://{settings.CHROMA_HOST}:{settings.CHROMA_PORT}/api/v2"


def _col_base() -> str:
    return f"{_base()}/tenants/{_TENANT}/databases/{_DATABASE}/collections"


def _ensure_collection() -> str:
    """get_or_create the collection (cosine space) and cache its id."""
    global _collection_id
    if _collection_id:
        return _collection_id
    resp = httpx.post(
        _col_base(),
        json={
            "name": settings.CHROMA_COLLECTION,
            "metadata": {"hnsw:space": "cosine"},
            "get_or_create": True,
        },
        timeout=30,
    )
    resp.raise_for_status()
    _collection_id = resp.json()["id"]
    logger.info(f"[chroma] collection ready id={_collection_id}")
    return _collection_id


def index_chunks(document_id: str, user_id: str, chunks: List[str]) -> int:
    if not chunks:
        return 0
    cid = _ensure_collection()
    model = get_embedding_model()
    embeddings = model.encode(chunks, normalize_embeddings=True).tolist()
    import uuid
    ids = [str(uuid.uuid4()) for _ in chunks]
    metadatas = [{"document_id": document_id, "user_id": user_id} for _ in chunks]

    resp = httpx.post(
        f"{_col_base()}/{cid}/add",
        json={"ids": ids, "embeddings": embeddings, "documents": chunks, "metadatas": metadatas},
        timeout=60,
    )
    resp.raise_for_status()
    logger.info(f"[chroma] indexed {len(chunks)} chunks for {document_id}")
    return len(chunks)


def search_similar(query: str, document_ids: List[str], top_k: int = 5) -> List[Dict]:
    if not document_ids:
        return []
    cid = _ensure_collection()
    model = get_embedding_model()
    query_emb = model.encode([query], normalize_embeddings=True).tolist()

    resp = httpx.post(
        f"{_col_base()}/{cid}/query",
        json={
            "query_embeddings": query_emb,
            "n_results": top_k,
            "where": {"document_id": {"$in": document_ids}},
            "include": ["documents", "metadatas", "distances"],
        },
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    docs = (data.get("documents") or [[]])[0]
    metas = (data.get("metadatas") or [[]])[0]
    ids = (data.get("ids") or [[]])[0]
    dists = (data.get("distances") or [[]])[0]

    results = []
    for text, meta, cid_, dist in zip(docs, metas, ids, dists):
        results.append({
            "text": text,
            "document_id": (meta or {}).get("document_id"),
            "chunk_id": cid_,
            "score": 1.0 - float(dist),  # cosine distance → similarity
        })
    return results


def delete_document_vectors(document_id: str) -> None:
    cid = _ensure_collection()
    resp = httpx.post(
        f"{_col_base()}/{cid}/delete",
        json={"where": {"document_id": document_id}},
        timeout=30,
    )
    resp.raise_for_status()
    logger.info(f"[chroma] deleted vectors for {document_id}")
