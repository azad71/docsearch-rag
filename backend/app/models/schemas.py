from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: str
    filename: str
    file_size: int
    upload_date: str
    chunk_count: int
    status: str


class DocumentListReponse(BaseModel):
    documents: list[DocumentResponse]


class DeleteResponse(BaseModel):
    message: str
    doc_id: str


class UploadAcceptedResponse(BaseModel):
    doc_id: str
    filename: str
    status: str
