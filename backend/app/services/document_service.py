"""Document ingestion — reuses the existing parse/chunk/embed/index pipeline.

Local filesystem storage + FAISS only (no S3 / OpenSearch).
"""
import hashlib
import logging
from typing import Tuple

import mlflow
from app.services import doc_parser
from app.services import local_storage
from app.services import vectors

logger = logging.getLogger(__name__)


def hash_bytes(file_bytes: bytes) -> str:
    """SHA-256 hex digest of raw upload bytes — used to detect a repeat upload of
    the same content so we can skip re-parsing/re-embedding it."""
    return hashlib.sha256(file_bytes).hexdigest()

# mimetype → extension, mirrors the allowed upload types
EXT_BY_CONTENT_TYPE = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "text/plain": "txt",
}


def save_and_parse(file_bytes: bytes, content_type: str) -> Tuple[str, str, str]:
    """Persist the file locally and extract its text.

    Returns (file_path, ext, parsed_text).
    """
    ext = EXT_BY_CONTENT_TYPE.get(content_type)
    if not ext:
        raise ValueError(f"Unsupported file type: {content_type}")

    file_path = local_storage.upload_file(file_bytes, content_type, ext)
    parsed_text = doc_parser.extract_text(file_bytes, ext)
    logger.info(f"[document] saved {file_path} parsed {len(parsed_text)} chars")
    return file_path, ext, parsed_text


def index_document(document_id: str, user_id: str, parsed_text: str) -> int:
    """Chunk + embed + index the parsed text into the active vector store. Returns chunk count."""
    chunks = doc_parser.chunk_text(parsed_text)
    if not chunks:
        logger.warning(f"[document] {document_id} produced 0 chunks")
        return 0
    count = vectors.index_chunks(document_id, user_id, chunks)
    logger.info(f"[document] indexed {count} chunks for {document_id}")
    return count


@mlflow.trace(name="vector_retrieve", span_type="RETRIEVER")
def search_chunks(query: str, document_ids: list, top_k: int = 6) -> list:
    """Semantic search over the given documents' chunks (FAISS or S3 Vectors)."""
    return vectors.search_similar(query, document_ids, top_k=top_k)


def delete_document_vectors(document_id: str) -> None:
    vectors.delete_document_vectors(document_id)
