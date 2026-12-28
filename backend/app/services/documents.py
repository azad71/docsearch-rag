import json
from collections.abc import AsyncIterator

import aiosqlite
import redis.asyncio as aioredis

from app.config.enum import UploadStatus
from app.config.settings import settings
from app.utils.helper import get_doc_key
from app.utils.response import error_body, format_response


async def document_status_events(doc_id: str) -> AsyncIterator[str]:
    TERMINAL = {UploadStatus.READY.value, UploadStatus.FAILED.value}

    async with aiosqlite.connect(settings.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT status, chunk_count FROM documents WHERE id = ?", (doc_id,)
        )
        row = await cursor.fetchone()

        if row is None:
            yield format_response(
                "error", error_body("document_not_found", "Document not found.")
            )
            return

        # In case FE connects after task is already finished or failed
        current_status = row["status"]
        if current_status in TERMINAL:
            yield format_response(
                current_status,
                {"status": current_status, "chunk_count": row["chunk_count"]},
            )
            return

        r = aioredis.from_url(settings.REDIS_URL)
        pubsub = r.pubsub()
        await pubsub.subscribe(get_doc_key(doc_id))
        try:
            async for message in pubsub.listen():
                if message["type"] != "message":
                    continue
                data = json.loads(message["data"])
                status = data.get("status", "")
                yield format_response(status, data)
                if status in TERMINAL:
                    break
        finally:
            await pubsub.unsubscribe(get_doc_key(doc_id))
            await r.close()
