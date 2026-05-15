from datetime import datetime, timezone
from elasticsearch import Elasticsearch, helpers

from backend.app.config import settings
from backend.app.services.chunker import Chunk

_client: Elasticsearch | None = None


def get_client() -> Elasticsearch:
    global _client
    if _client is None:
        _client = Elasticsearch(
            f"http://{settings.es_host}:{settings.es_port}",
            basic_auth=(settings.es_user, settings.es_password),
            request_timeout=30,
        )
    return _client


def ensure_index():
    es = get_client()
    if es.indices.exists(index=settings.es_index):
        return

    es.indices.create(
        index=settings.es_index,
        body={
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
                "analysis": {
                    "analyzer": {
                        "korean": {
                            "type": "custom",
                            "tokenizer": "nori_tokenizer",
                            "filter": ["lowercase", "nori_readingform"],
                        }
                    }
                },
            },
            "mappings": {
                "properties": {
                    "chunk_id": {"type": "keyword"},
                    "document_id": {"type": "keyword"},
                    "filename": {"type": "keyword"},
                    "article_title": {"type": "text", "analyzer": "korean"},
                    "content": {"type": "text", "analyzer": "korean"},
                    "chunk_index": {"type": "integer"},
                    "embedding": {
                        "type": "dense_vector",
                        "dims": settings.embedding_dim,
                        "index": True,
                        "similarity": "cosine",
                    },
                    "uploaded_at": {"type": "date"},
                }
            },
        },
    )


def index_chunks(
    chunks: list[Chunk],
    embeddings: list[list[float]],
    filename: str,
):
    es = get_client()
    now = datetime.now(timezone.utc).isoformat()

    actions = []
    for chunk, emb in zip(chunks, embeddings):
        actions.append({
            "_index": settings.es_index,
            "_id": chunk.chunk_id,
            "_source": {
                "chunk_id": chunk.chunk_id,
                "document_id": chunk.document_id,
                "filename": filename,
                "article_title": chunk.article_title,
                "content": chunk.content,
                "chunk_index": chunk.chunk_index,
                "embedding": emb,
                "uploaded_at": now,
            },
        })

    helpers.bulk(es, actions, refresh=True)


def search_similar(
    query_embedding: list[float],
    top_k: int = 5,
    document_id: str | None = None,
) -> list[dict]:
    es = get_client()

    knn = {
        "field": "embedding",
        "query_vector": query_embedding,
        "k": top_k,
        "num_candidates": top_k * 10,
    }
    if document_id:
        knn["filter"] = {"term": {"document_id": document_id}}

    resp = es.search(
        index=settings.es_index,
        knn=knn,
        size=top_k,
    )

    results = []
    for hit in resp["hits"]["hits"]:
        src = hit["_source"]
        results.append({
            "chunk_id": src["chunk_id"],
            "document_id": src["document_id"],
            "article_title": src.get("article_title", ""),
            "content": src["content"],
            "score": hit["_score"],
        })

    return results


def list_documents() -> list[dict]:
    es = get_client()

    resp = es.search(
        index=settings.es_index,
        body={
            "size": 0,
            "aggs": {
                "documents": {
                    "terms": {"field": "document_id", "size": 100},
                    "aggs": {
                        "filename": {"terms": {"field": "filename", "size": 1}},
                        "uploaded_at": {"max": {"field": "uploaded_at"}},
                    },
                }
            },
        },
    )

    docs = []
    for bucket in resp["aggregations"]["documents"]["buckets"]:
        doc_id = bucket["key"]
        filename_buckets = bucket["filename"]["buckets"]
        filename = filename_buckets[0]["key"] if filename_buckets else "unknown"
        docs.append({
            "document_id": doc_id,
            "filename": filename,
            "total_chunks": bucket["doc_count"],
            "uploaded_at": bucket["uploaded_at"]["value_as_string"],
        })

    return docs


def delete_document(document_id: str):
    es = get_client()
    es.delete_by_query(
        index=settings.es_index,
        body={"query": {"term": {"document_id": document_id}}},
        refresh=True,
    )
