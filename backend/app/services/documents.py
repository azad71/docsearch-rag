import aiosqlite

from app.config.enum import UploadStatus
from app.config.settings import settings


async def get_document(doc_id: str) -> aiosqlite.Row | None:
    async with aiosqlite.connect(settings.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            SELECT id, filename, file_size, upload_date, chunk_count, status, error_message
            FROM documents WHERE id = ?
            """,
            (doc_id,),
        )
        return await cursor.fetchone()


async def find_document_by_hash(content_hash: str) -> aiosqlite.Row | None:
    async with aiosqlite.connect(settings.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            SELECT id, filename, status FROM documents
            WHERE content_hash = ? AND status != ?
            """,
            (content_hash, UploadStatus.FAILED.value),
        )
        return await cursor.fetchone()


async def mark_document_failed(doc_id: str, error_message: str) -> None:
    async with aiosqlite.connect(settings.DB_PATH) as db:
        await db.execute(
            "UPDATE documents SET status = ?, error_message = ? WHERE id = ?",
            (UploadStatus.FAILED.value, error_message, doc_id),
        )
        await db.commit()
