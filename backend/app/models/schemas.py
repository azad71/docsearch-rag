from typing import Literal

from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    id: str
    filename: str
    file_size: int
    upload_date: str
    chunk_count: int
    status: str
    error_message: str | None = None


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]


class DeleteResponse(BaseModel):
    message: str
    doc_id: str


class UploadAcceptedResponse(BaseModel):
    doc_id: str
    filename: str
    status: str


class ChatMessage(BaseModel):
    # No "system" role: clients must not be able to write system instructions.
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1)
