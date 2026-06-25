import mlflow
from app.core.runtime_settings import get_storage_mode
from typing import List, Dict


def index_chunks(document_id: str, user_id: str, chunks: List[str]) -> int:
    if get_storage_mode() == "local":
        from app.services import faiss_service
        return faiss_service.index_chunks(document_id, user_id, chunks)
    from app.services.vector_service import index_chunks as _index
    return _index(document_id, user_id, chunks)


@mlflow.trace(name="vector_search", span_type="RETRIEVER")
def search_similar(query: str, document_ids: List[str], top_k: int = 5) -> List[Dict]:
    if get_storage_mode() == "local":
        from app.services import faiss_service
        return faiss_service.search_similar(query, document_ids, top_k)
    from app.services.vector_service import search_similar as _search
    return _search(query, document_ids, top_k)


def delete_document_vectors(document_id: str) -> None:
    if get_storage_mode() == "local":
        from app.services import faiss_service
        faiss_service.delete_document_vectors(document_id)
    else:
        from app.services.vector_service import delete_document_vectors as _delete
        _delete(document_id)
