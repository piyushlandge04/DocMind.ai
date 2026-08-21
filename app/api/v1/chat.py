import logging
from typing import Optional
import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_optional_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import ChatService

logger = logging.getLogger("rag_chatbot.api.chat")

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post(
    "",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Chat with documents",
    description=(
        "Executes a conversational RAG turn: "
        "User Query -> Conversation History -> BGE-M3 Embeddings -> Qdrant Semantic Retrieval -> Grounded LLM Generation -> Relational Citation Logging."
    ),
)
async def chat_with_documents(
    request: ChatRequest,
    current_user: User = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    """
    RAG Chatbot inference endpoint generating factual, grounded responses
    isolated to documents and vectors owned by the authenticated current_user.
    """
    chat_service = ChatService(db=db)
    return await chat_service.chat(request=request, user_id=current_user.id)
