from pydantic import BaseModel


class UploadResponse(BaseModel):
    doc_id: str
    filename: str
    num_chunks: int
    num_pages: int | None
    message: str


class DocumentInfo(BaseModel):
    doc_id: str
    filename: str
    num_chunks: int
    num_pages: int | None


class SourceReference(BaseModel):
    filename: str
    page: int | None
    chunk_index: int
    snippet: str


class QueryRequest(BaseModel):
    question: str
    chat_history: list[dict[str, str]] = []


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[SourceReference]
    time_taken_seconds: float


class DeleteResponse(BaseModel):
    doc_id: str
    message: str
