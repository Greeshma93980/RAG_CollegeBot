from typing import Any

from pydantic import BaseModel, Field


class ConversationCreate(BaseModel):
    title: str | None = None


class QueryRequest(BaseModel):
    question: str
    conversation_id: str | None = None
    top_k: int | None = None


class FeedbackRequest(BaseModel):
    message_id: str
    rating: int
    comment: str | None = None


class QueryResponse(BaseModel):
    answer: str
    sources: list[dict[str, Any]] = Field(default_factory=list)
    is_grounded: bool
    conversation_id: str
    message_id: str | None = None
