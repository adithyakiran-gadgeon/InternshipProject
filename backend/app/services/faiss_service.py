import os
import uuid
import pickle
import logging
import numpy as np
from typing import List, Dict

logger = logging.getLogger(__name__)

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    faiss = None
    FAISS_AVAILABLE = False

UPLOAD_DIR = "/app/uploads"
FAISS_DATA_PATH = os.path.join(UPLOAD_DIR, "faiss_data.pkl")
EMBEDDING_DIM = 384

_index = None
_metadata: List[dict] = []
_model = None


def get_embedding_model():
    """Lazy-loaded sentence-transformers model (all-MiniLM-L6-v2, 384-dim)."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    return _model


def _ensure_dir():
    os.makedirs(UPLOAD_DIR, exist_ok=True)


def _load():
    global _index, _metadata
    _ensure_dir()
    if os.path.exists(FAISS_DATA_PATH):
        try:
            with open(FAISS_DATA_PATH, "rb") as f:
                data = pickle.load(f)
            idx = data["index"]
            _ = idx.ntotal  # sanity-check the unpickled index is usable on this faiss build
            _index = idx
            _metadata = data["metadata"]
            return
        except Exception as exc:
            # Corrupt / build-incompatible pickle — don't crash, just rebuild from empty.
            logger.warning(f"[faiss] could not load {FAISS_DATA_PATH} ({exc}); starting fresh index")
    _index = faiss.IndexFlatIP(EMBEDDING_DIM)
    _metadata = []


def _save():
    _ensure_dir()
    with open(FAISS_DATA_PATH, "wb") as f:
        pickle.dump({"index": _index, "metadata": _metadata}, f)


def _get_index():
    global _index
    if _index is None:
        _load()
    return _index


def index_chunks(document_id: str, user_id: str, chunks: List[str]) -> int:
    if not FAISS_AVAILABLE:
        raise RuntimeError("faiss-cpu is not installed. Run: pip install faiss-cpu")

    idx = _get_index()
    model = get_embedding_model()

    embeddings = model.encode(chunks, normalize_embeddings=True).astype(np.float32)
    for chunk in chunks:
        _metadata.append({
            "chunk_id": str(uuid.uuid4()),
            "document_id": document_id,
            "user_id": user_id,
            "text": chunk,
        })

    idx.add(embeddings)
    _save()
    return len(chunks)


def search_similar(query: str, document_ids: List[str], top_k: int = 5) -> List[Dict]:
    if not FAISS_AVAILABLE:
        return []

    idx = _get_index()

    if idx.ntotal == 0:
        return []

    model = get_embedding_model()
    query_vec = model.encode([query], normalize_embeddings=True).astype(np.float32)

    k = min(idx.ntotal, top_k * max(10, len(document_ids) * 3))
    scores, indices = idx.search(query_vec, k)

    doc_id_set = set(document_ids)
    results = []
    for score, idx_val in zip(scores[0], indices[0]):
        if idx_val < 0:
            continue
        meta = _metadata[idx_val]
        if meta["document_id"] in doc_id_set:
            results.append({
                "text": meta["text"],
                "document_id": meta["document_id"],
                "chunk_id": meta["chunk_id"],
                "score": float(score),
            })
            if len(results) >= top_k:
                break

    return results


def delete_document_vectors(document_id: str) -> None:
    if not FAISS_AVAILABLE:
        return

    global _index, _metadata

    remaining = [m for m in _metadata if m["document_id"] != document_id]
    if len(remaining) == len(_metadata):
        return  # nothing to delete

    if not remaining:
        _index = faiss.IndexFlatIP(EMBEDDING_DIM)
        _metadata = []
        _save()
        return

    model = get_embedding_model()
    texts = [m["text"] for m in remaining]
    embeddings = model.encode(texts, normalize_embeddings=True).astype(np.float32)

    new_idx = faiss.IndexFlatIP(EMBEDDING_DIM)
    new_idx.add(embeddings)
    _index = new_idx
    _metadata = remaining
    _save()
