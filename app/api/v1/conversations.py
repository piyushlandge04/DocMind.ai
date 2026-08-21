import logging
from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_optional_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.conversation import (
    ConversationCreate,
    ConversationDetail,
    ConversationSummary,
    ConversationUpdate,
)
from app.services.conversation_service import ConversationService

logger = logging.getLogger("rag_chatbot.api.conversations")

router = APIRouter(prefix="/conversations", tags=["Conversations"])


@router.post(
    "",
    response_model=ConversationSummary,
    status_code=status.HTTP_201_CREATED,
    summary="Create conversation",
    description="Creates a new conversation thread in PostgreSQL for the authenticated user.",
)
async def create_conversation(
    request: ConversationCreate,
    current_user: User = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
) -> ConversationSummary:
    service = ConversationService(db=db)
    return await service.create_conversation(request=request, user_id=current_user.id)


@router.get(
    "",
    response_model=List[ConversationSummary],
    status_code=status.HTTP_200_OK,
    summary="List conversations",
    description="Lists past conversation threads owned by the authenticated user ordered by updated_at descending.",
)
async def list_conversations(
    limit: int = Query(50, ge=1, le=100),
    skip: int = Query(0, ge=0),
    current_user: User = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[ConversationSummary]:
    service = ConversationService(db=db)
    return await service.list_conversations(user_id=current_user.id, limit=limit, skip=skip)


@router.get(
    "/{conversation_id}",
    response_model=ConversationDetail,
    status_code=status.HTTP_200_OK,
    summary="Get conversation details",
    description="Loads all user and assistant messages with source citations for a user's conversation thread.",
)
async def get_conversation(
    conversation_id: uuid.UUID,
    current_user: User = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
) -> ConversationDetail:
    service = ConversationService(db=db)
    return await service.get_conversation(conversation_id=conversation_id, user_id=current_user.id)


@router.patch(
    "/{conversation_id}",
    response_model=ConversationSummary,
    status_code=status.HTTP_200_OK,
    summary="Rename conversation",
    description="Updates the title of a conversation thread owned by the authenticated user.",
)
async def update_conversation(
    conversation_id: uuid.UUID,
    request: ConversationUpdate,
    current_user: User = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
) -> ConversationSummary:
    service = ConversationService(db=db)
    return await service.update_conversation(
        conversation_id=conversation_id, request=request, user_id=current_user.id
    )


@router.delete(
    "/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete conversation",
    description="Deletes a conversation thread and cascades its messages and citations from PostgreSQL.",
)
async def delete_conversation(
    conversation_id: uuid.UUID,
    current_user: User = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    service = ConversationService(db=db)
    await service.delete_conversation(conversation_id=conversation_id, user_id=current_user.id)
