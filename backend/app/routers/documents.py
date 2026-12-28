import asyncio
import hashlib
import logging
from pathlib import Path

import aiosqlite
from fastapi import APIRouter, Depends, HTTPException
from uuid_utils import uuid7

from app.config.enum import UploadStatus
from app.config.settings import settings
from app.models.schemas import (
    DeleteResponse,
    DocumentListResponse,
    DocumentResponse,
    UploadAcceptedResponse,
)
from app.services.documents import (
    find_document_by_hash,
    get_document,
    mark_document_failed,
)
from app.services.ingestion import create_doc_record, delete_document
from app.validations.file_validator import FileValidator, validate_file
from app.worker.tasks import GENERAL_ERROR_MESSAGE, ingest_document_task

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])


@router.post("/upload", response_model=UploadAcceptedResponse, status_code=202)
async def upload_document(payload: FileValidator = Depends(validate_file)):
    content_hash = hashlib.sha256(payload.content).hexdigest()
    existing = await find_document_by_hash(content_hash)
    if existing:
        return UploadAcceptedResponse(
            doc_id=existing["id"],
            filename=existing["filename"],
            status=existing["status"],
        )

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    doc_id = str(uuid7())
    file_path = upload_dir / f"{doc_id}{payload.suffix}"

    try:
        file_path.write_bytes(payload.content)
        await create_doc_record(
            doc_id, payload.filename, payload.file_size, content_hash
        )

        # Pass only the stored file name: the worker may run in a container
        # where the host's absolute path does not exist.
        await asyncio.to_thread(
            ingest_document_task.delay,  # type: ignore[attr-defined]
            file_path.name,
            payload.filename,
            payload.file_size,
            doc_id,
        )
    except Exception as e:
        logger.exception("Failed to queue document %s", doc_id)
        if file_path.exists():
            file_path.unlink()
        await mark_document_failed(doc_id, GENERAL_ERROR_MESSAGE)
        raise HTTPException(
            status_code=500, detail="Failed to process document."
        ) from e

    return UploadAcceptedResponse(
        doc_id=doc_id, filename=payload.filename, status=UploadStatus.QUEUED.value
    )


@router.get("/{doc_id}", response_model=DocumentResponse)
async def get_document_by_id(doc_id: str):
    row = await get_document(doc_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    return DocumentResponse(**dict(row))


@router.get("", response_model=DocumentListResponse)
async def get_documents():
    async with aiosqlite.connect(settings.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        rows = await db.execute_fetchall(
            """
            SELECT id, filename, file_size, upload_date, chunk_count, status, error_message
            FROM documents ORDER BY upload_date DESC
            """
        )
    return DocumentListResponse(
        documents=[DocumentResponse(**dict(row)) for row in rows]
    )


@router.delete("/{id}", response_model=DeleteResponse)
async def remove_document(id: str):
    try:
        doc_id = str(id)
        await delete_document(doc_id)
        # TODO Delete semantic cache
    except Exception as e:
        logger.exception("Failed to delete document %s", id)
        raise HTTPException(status_code=500, detail="Failed to delete document.") from e

    return DeleteResponse(message="Document deleted successfully", doc_id=doc_id)
