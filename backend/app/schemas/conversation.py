from datetime import datetime
from typing import List, Optional
import uuid
from pydantic import BaseModel, ConfigDict, Field
from app.models.conversation import MessageRole


class CitationItemResponse(BaseModel):
    """Citation reference item in message."""

    id: uuid.UUID
    document_id: Optional[uuid.UUID] = None
    chunk_id: Optional[uuid.UUID] = None
    filename: Optional[str] = None
    page: Optional[int] = None
    sheet: Optional[str] = None
    row: Optional[int] = None
    slide: Optional[int] = None
    similarity_score: float
    cited_text_snippet: str

    model_config = ConfigDict(from_attributes=True)


class MessageItemResponse(BaseModel):
    """Individual message response inside a conversation."""

    id: uuid.UUID
    conversation_id: uuid.UUID
    role: MessageRole
    content: str
    token_count: Optional[int] = None
    created_at: datetime
    sources: List[CitationItemResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class ConversationCreate(BaseModel):
    """Request schema for creating a new conversation thread."""

    title: Optional[str] = Field("New Conversation", max_length=255)


class ConversationUpdate(BaseModel):
    """Request schema for renaming/updating a conversation."""

    title: str = Field(..., min_length=1, max_length=255)


class ConversationSummary(BaseModel):
    """Summary representation for conversation lists."""

    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class ConversationDetail(BaseModel):
    """Detailed conversation representation with message history."""

    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime
    messages: List[MessageItemResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
