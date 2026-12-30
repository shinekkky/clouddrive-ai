"""AI Assistant API contracts."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class Citation(BaseModel):
    file_id: str
    file_name: str
    chunk_id: str | None = None
    chunk_index: int | None = None
    source: str | None = None
    source_position: int | None = None
    snippet: str
    citation_number: int | None = None
    score: float | None = None


class AssistantMessageOut(BaseModel):
    id: str
    role: str
    content: str
    citations: list = Field(default_factory=list)
    refused: bool = False
    created_at: datetime


class AssistantQueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = None
    file_ids: list[str] | None = None


class AssistantQueryResponse(BaseModel):
    status: str  # answered | refused | unavailable | not_found
    conversation_id: str | None = None
    message_id: str | None = None
    content: str | None = None
    citations: list[Citation] = Field(default_factory=list)
    reason: str | None = None


class ConversationSummary(BaseModel):
    id: str
    title: str | None
    message_count: int
    created_at: datetime
    updated_at: datetime


class ConversationListResponse(BaseModel):
    items: list[ConversationSummary]


class MessageListResponse(BaseModel):
    items: list[AssistantMessageOut]


class SummaryRequest(BaseModel):
    file_id: str


class CompareRequest(BaseModel):
    file_ids: list[str] = Field(min_length=2, max_length=5)
