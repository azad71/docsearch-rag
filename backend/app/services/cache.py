import asyncio
import uuid
from datetime import datetime, timezone

from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    FilterSelector,
    MatchValue,
    PointStruct,
    Range,
    VectorParams,
)
from qdrant_client import QdrantClient

from app.config.settings import settings
from app.services.embeddings import get_embedding_model

EMBEDDING_DIM = 768


def _get_qdrant():
    return QdrantClient(url=settings.QDRANT_URL)


def _ensure_cache_collection(client: QdrantClient):
    existing = {c.name for c in client.get_collections().collections}
    if settings.CACHE_COLLECTION not in existing:
        client.create_collection(
            collection_name=settings.CACHE_COLLECTION,
            vectors_config=VectorParams(
                size=EMBEDDING_DIM, distance=Distance.COSINE)
        )


def _search(query_vector: list[float], query_filter: Filter | None) -> dict | None:
    client = _get_qdrant()
    _ensure_cache_collection(client)

    results = client.query_points(
        collection_name=settings.CACHE_COLLECTION,
        query=query_vector,
        query_filter=query_filter,
        limit=1,
        with_payload=True,
        score_threshold=settings.CACHE_SIMILARITY_THRESHOLD,
    )

    if not results.points:
        return None

    payload = results.points[0].payload
    if not payload:
        return None

    return {
        "answer": payload["answer"],
        "sources": payload["sources"],
    }


def _upsert(query_vector: list[float], query: str, answer: str, sources: list[dict], doc_id: str | None = None):
    client = _get_qdrant()
    _ensure_cache_collection(client)
    timestamp = datetime.now(timezone.utc).timestamp()
    client.upsert(
        collection_name=settings.CACHE_COLLECTION,
        points=[
            PointStruct(
                id=str(uuid.uuid7()),
                vector=query_vector,
                payload={
                    "query": query,
                    "answer": answer,
                    "sources": sources,
                    "doc_id": doc_id,
                    "created_at": timestamp
                }
            )
        ]
    )


def _delete():
    client = _get_qdrant()
    _ensure_cache_collection(client)
    cutoff = datetime.now(timezone.utc).timestamp() - \
        (settings.CACHE_TTL_HOURS * 3600)

    client.delete(
        collection_name=settings.CACHE_COLLECTION,
        points_selector=FilterSelector(
            filter=Filter(
                must=[
                    FieldCondition(
                        key="created_at",
                        range=Range(lt=cutoff)
                    )
                ]
            )
        )
    )


async def cache_lookup(query: str, doc_id: str | None = None) -> dict | None:
    if not settings.CACHE_ENABLED:
        return None

    embed_model = get_embedding_model()
    query_vector = await asyncio.to_thread(embed_model.embed_query, query)

    query_filter = None
    if settings.CACHE_SCOPE == "document" and doc_id:
        query_filter = Filter(
            must=[FieldCondition(key="doc_id", match=MatchValue(value=doc_id))]
        )

    return await asyncio.to_thread(_search, query_vector, query_filter)


async def cache_store(query: str, query_vector: list[float], answer: str, sources: list[dict], doc_id: str | None = None):
    if not settings.CACHE_ENABLED:
        return

    await asyncio.to_thread(_upsert, query_vector, query, answer, sources, doc_id)


async def cache_cleanup():
    await asyncio.to_thread(_delete)
