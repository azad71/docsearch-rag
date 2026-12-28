import aiosqlite

from app.config.settings import settings


async def get_document(doc_id: str) -> aiosqlite.Row | None:
    async with aiosqlite.connect(settings.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            SELECT id, filename, file_size, upload_date, chunk_count, status
            FROM documents WHERE id = ?
            """,
            (doc_id,),
        )
        return await cursor.fetchone()
