from pathlib import Path

from fastapi import File, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict

from app.config.settings import settings


class FileValidator(BaseModel):
    content: bytes
    filename: str
    file_size: int
    suffix: str

    model_config = ConfigDict(frozen=True)


async def validate_file(file: UploadFile = File(...)) -> FileValidator:
    raw_name = file.filename or ""
    filename = Path(raw_name).name
    suffix = Path(filename).suffix.lower()

    if not filename:
        raise HTTPException(status_code=400, detail="No filename provided.")

    if suffix not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '{suffix}'. Only PDF and TXT files are accepted",
        )

    if file.size is not None and file.size > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the maximum limit. Maximum allowed size is 50 MB",
        )

    content = await file.read()
    file_size = len(content)

    if file_size == 0:
        raise HTTPException(status_code=400, detail="Upload file is empty.")

    if file_size > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({file_size / (1024 * 1024):.1f}) MB. Maximum allowed size is 50 MB",
        )

    return FileValidator(
        content=content, filename=filename, file_size=file_size, suffix=suffix
    )
