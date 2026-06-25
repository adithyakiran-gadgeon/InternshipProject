# pyrefly: ignore [missing-import]
from opensearchpy import OpenSearch, RequestsHttpConnection
from sentence_transformers import SentenceTransformer
from typing import List, Dict
import uuid
import mlflow
from app.core.config import settings

_model = None

def get_embedding_model():
    global _model
    if _model is None:
        _model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    return _model


def get_client() -> OpenSearch:
    return OpenSearch(
        hosts=[{"host": settings.OPENSEARCH_HOST, "port": 443}],
        http_auth=None,  # Uses AWS IAM via RequestsAWSV4SignerAuth in production
        use_ssl=True,
        verify_certs=True,
        connection_class=RequestsHttpConnection,
    )


def ensure_index():
    client = get_client()
    index = settings.OPENSEARCH_INDEX
    if not client.indices.exists(index=index):
        client.indices.create(
            index=index,
            body={
                "settings": {"index": {"knn": True}},
                "mappings": {
                    "properties": {
                        "document_id": {"type": "keyword"},
                        "user_id": {"type": "keyword"},
                        "chunk_id": {"type": "keyword"},
                        "text": {"type": "text"},
                        "embedding": {
                            "type": "knn_vector",
                            "dimension": 384,
                            "method": {
                                "name": "hnsw",
                                "space_type": "cosinesimil",
                                "engine": "nmslib",
                            },
                        },
                    }
                },
            },
        )


def index_chunks(document_id: str, user_id: str, chunks: List[str]) -> int:
    ensure_index()
    client = get_client()
    model = get_embedding_model()
    embeddings = model.encode(chunks).tolist()

    actions = []
    for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        doc = {
            "document_id": document_id,
            "user_id": user_id,
            "chunk_id": str(uuid.uuid4()),
            "text": chunk,
            "embedding": embedding,
        }
        actions.append({"index": {"_index": settings.OPENSEARCH_INDEX}})
        actions.append(doc)

    if actions:
        client.bulk(body=actions)

    return len(chunks)


def search_similar(query: str, document_ids: List[str], top_k: int = 5) -> List[Dict]:
    client = get_client()
    model = get_embedding_model()
    query_embedding = model.encode([query])[0].tolist()

    body = {
        "size": top_k,
        "query": {
            "bool": {
                "must": [{"knn": {"embedding": {"vector": query_embedding, "k": top_k}}}],
                "filter": [{"terms": {"document_id": document_ids}}],
            }
        },
        "_source": ["text", "document_id", "chunk_id"],
    }

    response = client.search(index=settings.OPENSEARCH_INDEX, body=body)
    hits = response["hits"]["hits"]
    return [
        {
            "text": h["_source"]["text"],
            "document_id": h["_source"]["document_id"],
            "chunk_id": h["_source"]["chunk_id"],
            "score": h["_score"],
        }
        for h in hits
    ]


def delete_document_vectors(document_id: str):
    client = get_client()
    client.delete_by_query(
        index=settings.OPENSEARCH_INDEX,
        body={"query": {"term": {"document_id": document_id}}},
    )