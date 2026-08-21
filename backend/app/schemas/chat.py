from typing import Any, Dict, List, Optional
import uuid
from pydantic import BaseModel, ConfigDict, Field


class ChatSourceItem(BaseModel):
    """Source reference item attached to RAG chat response."""

    document_id: str
    filename: str
    page: Optional[int] = None
    sheet: Optional[str] = None
    row: Optional[int] = None
    slide: Optional[int] = None
    score: float = Field(description="Cosine similarity score")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "document_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
                "filename": "sales.xlsx",
                "page": None,
                "sheet": "Sales",
                "row": 15,
                "score": 0.89,
            }
        },
    )


class ChatRequest(BaseModel):
    """Incoming chat query request contract."""

    question: str = Field(..., min_length=1, max_length=4000, description="User's query question")
    conversation_id: Optional[uuid.UUID] = Field(None, description="Existing conversation thread UUID (optional)")
    document_ids: Optional[List[uuid.UUID]] = Field(None, description="Filter search strictly to specific documents")
    top_k: Optional[int] = Field(None, ge=1, le=20, description="Override top-K chunks to retrieve")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "conversation_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "question": "What was the total revenue for Q2?",
            }
        }
    )


class ChatResponse(BaseModel):
    """Complete RAG Chat completion response contract."""

    conversation_id: uuid.UUID = Field(description="Conversation thread ID")
    answer: str = Field(description="Grounded AI generated answer")
    sources: List[ChatSourceItem] = Field(default_factory=list, description="Ranked source citations")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "conversation_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "answer": "According to the financial report, total Q2 revenue reached $1.2M [sales.xlsx | Sheet: Sales | Row 15].",
                "sources": [
                    {
                        "document_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
                        "filename": "sales.xlsx",
                        "page": None,
                        "sheet": "Sales",
                        "row": 15,
                        "score": 0.89,
                    }
                ],
            }
        },
    )
