import asyncio
import json
import sqlite3
from pathlib import Path

import redis

from app.config.enum import UploadStatus
from app.config.settings import settings
from app.services.ingestion import ingest_document
from app.utils.helper import get_doc_key
from app.worker.worker import celery_app


def _update_status(doc_id: str, status: UploadStatus):
    with sqlite3.connect(settings.DB_PATH) as conn:
        conn.execute(
            "UPDATE documents SET status = ? WHERE id = ?",
            (status.value, doc_id),
        )

        conn.commit()


def _publish(r: redis.Redis, doc_id: str, payload: dict):
    r.publish(get_doc_key(doc_id), json.dumps(payload))


@celery_app.task(name="app.worker.tasks.ingest_document_task")
def ingest_document_task(stored_name: str, filename: str, file_size: int, doc_id: str):
    file_path = str(Path(settings.UPLOAD_DIR) / stored_name)
    r = redis.from_url(settings.REDIS_URL)

    try:
        _update_status(doc_id, UploadStatus.PROCESSING)
        _publish(r, doc_id, {"status": UploadStatus.PROCESSING.value})

        result = asyncio.run(ingest_document(file_path, filename, file_size, doc_id))
        _publish(
            r,
            doc_id,
            {"status": UploadStatus.READY.value, "chunk_count": result["chunk_count"]},
        )
    except Exception as e:
        _update_status(doc_id, UploadStatus.FAILED)
        _publish(r, doc_id, {"status": UploadStatus.FAILED.value, "error": str(e)})
        raise
    finally:
        path = Path(file_path)
        if path.exists():
            path.unlink()
