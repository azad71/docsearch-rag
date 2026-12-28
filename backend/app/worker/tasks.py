import asyncio
import sqlite3
from pathlib import Path

from app.config.enum import UploadStatus
from app.config.settings import settings
from app.services.ingestion import DocumentError, ingest_document
from app.worker.worker import celery_app

GENERAL_ERROR_MESSAGE = "Something went wrong. Please upload the document again."


def _update_status(
    doc_id: str, status: UploadStatus, error_message: str | None = None
):
    with sqlite3.connect(settings.DB_PATH) as conn:
        conn.execute(
            "UPDATE documents SET status = ?, error_message = ? WHERE id = ?",
            (status.value, error_message, doc_id),
        )

        conn.commit()


@celery_app.task(name="app.worker.tasks.ingest_document_task")
def ingest_document_task(stored_name: str, filename: str, file_size: int, doc_id: str):
    file_path = str(Path(settings.UPLOAD_DIR) / stored_name)

    try:
        _update_status(doc_id, UploadStatus.PROCESSING)
        asyncio.run(ingest_document(file_path, filename, file_size, doc_id))
    except Exception as e:
        message = str(e) if isinstance(e, DocumentError) else GENERAL_ERROR_MESSAGE
        _update_status(doc_id, UploadStatus.FAILED, message)
        raise
    finally:
        path = Path(file_path)
        if path.exists():
            path.unlink()
