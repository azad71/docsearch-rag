import asyncio
from datetime import UTC, datetime

import aiosqlite
from langchain_text_splitters import RecursiveCharacterTextSplitter
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    FilterSelector,
    MatchValue,
    PointStruct,
    VectorParams,
)
from uuid_utils import uuid7

from app.config.enum import UploadStatus
from app.config.settings import settings
from app.services.embeddings import embed_texts
from app.utils.parsers import parse_document

EMBEDDING_DIM = 768

_CHUNK_SIZE_CHARS = 2000
_CHUNK_OVERLAP_CHARS = 200


class DocumentError(Exception):
    """An ingestion failure whose message is safe to show to the user."""


def _get_qdrant() -> QdrantClient:
    return QdrantClient(url=settings.QDRANT_URL)


def _ensure_collection(client: QdrantClient) -> None:
    existing = {c.name for c in client.get_collections().collections}
    if settings.QDRANT_COLLECTION not in existing:
        client.create_collection(
            collection_name=settings.QDRANT_COLLECTION,
            vectors_config=VectorParams(
                size=EMBEDDING_DIM,
                distance=Distance.COSINE,
            ),
        )


async def create_doc_record(
    doc_id: str, filename: str, file_size: int, content_hash: str
):
    upload_date = datetime.now(UTC).isoformat()
    async with aiosqlite.connect(settings.DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO documents
                (id, filename, file_size, upload_date, chunk_count, status, content_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                doc_id,
                filename,
                file_size,
                upload_date,
                0,
                UploadStatus.QUEUED.value,
                content_hash,
            ),
        )

        await db.commit()


async def ingest_document(
    file_path: str, filename: str, file_size: int, doc_id: str
) -> dict:
    pages = parse_document(file_path, filename)
    if not pages:
        raise DocumentError("Document is empty or could not be read.")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=_CHUNK_SIZE_CHARS,
        chunk_overlap=_CHUNK_OVERLAP_CHARS,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: list[dict] = []
    for page in pages:
        for chunk_text in splitter.split_text(page["text"]):
            chunks.append(
                {"text": chunk_text, "page_number": page["page_number"]})

    if not chunks:
        raise DocumentError("No text could be extracted after chunking.")

    texts = [c["text"] for c in chunks]
    vectors = await asyncio.to_thread(embed_texts, texts)

    def _upsert() -> None:
        client = _get_qdrant()
        _ensure_collection(client)
        points = [
            PointStruct(
                id=str(uuid7()),
                vector=vector,
                payload={
                    "doc_id": doc_id,
                    "doc_name": filename,
                    "page_number": chunk["page_number"],
                    "chunk_index": i,
                    "text": chunk["text"],
                },
            )
            for i, (chunk, vector) in enumerate(zip(chunks, vectors))
        ]

        client.upsert(
            collection_name=settings.QDRANT_COLLECTION,
            points=points,
        )

    await asyncio.to_thread(_upsert)

    try:
        async with aiosqlite.connect(settings.DB_PATH) as db:
            await db.execute(
                "UPDATE documents SET chunk_count = ?, status = ? WHERE id = ?",
                (len(chunks), UploadStatus.READY.value, doc_id),
            )

            await db.commit()
    except aiosqlite.Error as e:
        await asyncio.to_thread(_delete_vectors, doc_id)
        raise RuntimeError(
            f"Failed to save document metadata for {filename}") from e

    return {"chunk_count": len(chunks)}


async def delete_document(doc_id: str) -> None:
    """
    Delete metadata from db
    then delete all vectors for this doc from Qdrant,
    """

    async with aiosqlite.connect(settings.DB_PATH) as db:
        await db.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        await db.commit()

    await asyncio.to_thread(_delete_vectors, doc_id)


def _delete_vectors(doc_id: str) -> None:
    client = _get_qdrant()
    client.delete(
        collection_name=settings.QDRANT_COLLECTION,
        points_selector=FilterSelector(
            filter=Filter(
                must=[FieldCondition(
                    key="doc_id", match=MatchValue(value=doc_id))]
            )
        ),
    )
