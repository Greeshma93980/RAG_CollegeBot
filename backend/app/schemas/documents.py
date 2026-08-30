from typing import Any

from pydantic import BaseModel, Field


class DocumentUploadRequest(BaseModel):
    category: str = "General"
    department: str = "All"
    title: str | None = None


class DocumentResponse(BaseModel):
    id: str
    title: str
    filename: str
    file_size: int
    file_type: str
    category: str
    department: str
    status: str
    chunk_count: int
    error_message: str | None = None
    created_at: str | None = None


class ChunkPreview(BaseModel):
    id: str
    content: str
    page_number: int | None = None
    metadata: dict[str, Any] | None = None


class DocumentMetadataUpdate(BaseModel):
    title: str | None = None
    category: str | None = None
    department: str | None = None
