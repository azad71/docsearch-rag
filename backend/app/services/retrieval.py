import asyncio

from qdrant_client import QdrantClient
from qdrant_client.models import FieldCondition, Filter, MatchValue

from app.config.settings import settings
from app.services.embeddings import get_embedding_model


def _get_qdrant() -> QdrantClient:
    return QdrantClient(url=settings.QDRANT_URL)


def _search(query_vector: list[float], query_filter: Filter | None) -> list[dict]:
    client = _get_qdrant()
    results = client.query_points(
        collection_name=settings.QDRANT_COLLECTION,
        query=query_vector,
        query_filter=query_filter,
        limit=settings.TOP_K,
        with_payload=True,
    )

    found_vectors: list[dict] = []
    for r in results.points:
        if not r.payload:
            continue
        found_vectors.append(
            {
                "text": r.payload["text"],
                "doc_name": r.payload["doc_name"],
                "doc_id": r.payload["doc_id"],
                "page_number": r.payload["page_number"],
                "chunk_index": r.payload["chunk_index"],
                "score": r.score,
            }
        )

    return found_vectors


async def retrieve(query: str, doc_id: str | None = None) -> list[dict]:
    embed_model = get_embedding_model()
    query_vector = await asyncio.to_thread(embed_model.embed_query, query)

    query_filter = None
    if doc_id:
        query_filter = Filter(
            must=[FieldCondition(key="doc_id", match=MatchValue(value=doc_id))]
        )

    return await asyncio.to_thread(_search, query_vector, query_filter)


def build_context(chunks: list[dict]) -> str:
    parts = []
    for chunk in chunks:
        parts.append(
            f"[Source: {chunk['doc_name']}, Page {chunk['page_number']}]\n{chunk['text']}"
        )
    return "\n\n---\n\n".join(parts)
