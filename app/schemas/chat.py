from pydantic import BaseModel


class ChatRequest(BaseModel):
    question: str
    document_id: str | None = None  # None = search across all of the user's documents


class SourceChunk(BaseModel):
    document_id: str
    filename: str
    chunk_text: str
    score: float


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceChunk]
    cached: bool = False
