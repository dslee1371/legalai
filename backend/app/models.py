from pydantic import BaseModel


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    total_chunks: int
    status: str


class DocumentInfo(BaseModel):
    document_id: str
    filename: str
    total_chunks: int
    uploaded_at: str


class ChatRequest(BaseModel):
    question: str
    document_id: str | None = None
    top_k: int = 5


class RetrievedChunk(BaseModel):
    chunk_id: str
    document_id: str
    article_title: str
    content: str
    score: float


class ChatResponse(BaseModel):
    answer: str
    sources: list[RetrievedChunk]
