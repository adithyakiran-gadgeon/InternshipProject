"""Amazon S3 Vectors backend — production vector store.

Mirrors the faiss_service interface (index_chunks / search_similar /
delete_document_vectors) so the dispatcher can route to either one.

Uses the boto3 "s3vectors" client. Reuses the same MiniLM embedding model as
FAISS so vectors are comparable. The vector index is auto-provisioned on first
use (384-dim, cosine). Chunk text is stored as NON-filterable metadata so it
doesn't count against the filterable-metadata size limit; document_id/user_id
are filterable for per-document retrieval scoping.
"""
import logging
import uuid
from typing import List, Dict

import boto3
from botocore.exceptions import ClientError

from app.core.config import settings
from app.services.faiss_service import get_embedding_model

logger = logging.getLogger(__name__)

EMBEDDING_DIM = 384

_client = None
_index_ready = False


def _get_client():
    global _client
    if _client is None:
        _client = boto3.client(
            "s3vectors",
            region_name=settings.AWS_REGION,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID or None,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY or None,
        )
    return _client


def _ensure_index():
    """Create the vector bucket + index if they don't already exist (idempotent)."""
    global _index_ready
    if _index_ready:
        return
    if not settings.S3_VECTORS_BUCKET:
        raise RuntimeError("S3_VECTORS_BUCKET is not configured")

    client = _get_client()

    # Vector bucket
    try:
        client.create_vector_bucket(vectorBucketName=settings.S3_VECTORS_BUCKET)
        logger.info(f"[s3vectors] created vector bucket {settings.S3_VECTORS_BUCKET}")
    except ClientError as e:
        if e.response["Error"]["Code"] not in ("ConflictException", "BucketAlreadyExists", "BucketAlreadyOwnedByYou"):
            raise
    # Vector index
    try:
        client.create_index(
            vectorBucketName=settings.S3_VECTORS_BUCKET,
            indexName=settings.S3_VECTORS_INDEX,
            dimension=EMBEDDING_DIM,
            distanceMetric="cosine",
            dataType="float32",
            metadataConfiguration={"nonFilterableMetadataKeys": ["text"]},
        )
        logger.info(f"[s3vectors] created index {settings.S3_VECTORS_INDEX}")
    except ClientError as e:
        if e.response["Error"]["Code"] != "ConflictException":
            raise

    _index_ready = True


def index_chunks(document_id: str, user_id: str, chunks: List[str]) -> int:
    if not chunks:
        return 0
    _ensure_index()
    client = _get_client()
    model = get_embedding_model()

    embeddings = model.encode(chunks, normalize_embeddings=True)

    vectors = []
    for chunk, emb in zip(chunks, embeddings):
        vectors.append({
            "key": str(uuid.uuid4()),
            "data": {"float32": emb.tolist()},
            "metadata": {
                "document_id": document_id,
                "user_id": user_id,
                "text": chunk,
            },
        })

    # put_vectors accepts up to 500 vectors per call
    for i in range(0, len(vectors), 500):
        client.put_vectors(
            vectorBucketName=settings.S3_VECTORS_BUCKET,
            indexName=settings.S3_VECTORS_INDEX,
            vectors=vectors[i:i + 500],
        )

    logger.info(f"[s3vectors] indexed {len(vectors)} vectors for {document_id}")
    return len(vectors)


def search_similar(query: str, document_ids: List[str], top_k: int = 5) -> List[Dict]:
    if not document_ids:
        return []
    _ensure_index()
    client = _get_client()
    model = get_embedding_model()

    query_vec = model.encode([query], normalize_embeddings=True)[0].tolist()

    resp = client.query_vectors(
        vectorBucketName=settings.S3_VECTORS_BUCKET,
        indexName=settings.S3_VECTORS_INDEX,
        topK=top_k,
        queryVector={"float32": query_vec},
        returnMetadata=True,
        returnDistance=True,
        filter={"document_id": {"$in": document_ids}},
    )

    results = []
    for v in resp.get("vectors", []):
        meta = v.get("metadata", {}) or {}
        results.append({
            "text": meta.get("text", ""),
            "document_id": meta.get("document_id"),
            "chunk_id": v.get("key"),
            "score": 1.0 - float(v.get("distance", 1.0)),  # cosine distance → similarity
        })
    return results


def delete_document_vectors(document_id: str) -> None:
    """Delete all vectors for a document. S3 Vectors has no delete-by-filter, so
    we page through list_vectors, collect matching keys, and delete them."""
    _ensure_index()
    client = _get_client()

    keys, token = [], None
    while True:
        kwargs = dict(
            vectorBucketName=settings.S3_VECTORS_BUCKET,
            indexName=settings.S3_VECTORS_INDEX,
            returnMetadata=True,
            maxResults=500,
        )
        if token:
            kwargs["nextToken"] = token
        resp = client.list_vectors(**kwargs)
        for v in resp.get("vectors", []):
            if (v.get("metadata") or {}).get("document_id") == document_id:
                keys.append(v["key"])
        token = resp.get("nextToken")
        if not token:
            break

    for i in range(0, len(keys), 500):
        client.delete_vectors(
            vectorBucketName=settings.S3_VECTORS_BUCKET,
            indexName=settings.S3_VECTORS_INDEX,
            keys=keys[i:i + 500],
        )
    logger.info(f"[s3vectors] deleted {len(keys)} vectors for {document_id}")
