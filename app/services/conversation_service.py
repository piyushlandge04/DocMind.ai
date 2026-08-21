import logging
from typing import List, Optional
import uuid
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.core.exceptions import NotFoundException
from app.models.conversation import Conversation, Message, MessageCitation
from app.models.document import Document
from app.models.user import User
from app.schemas.conversation import (
    CitationItemResponse,
    ConversationCreate,
    ConversationDetail,
    ConversationSummary,
    ConversationUpdate,
    MessageItemResponse,
)
from app.services.base import BaseService

logger = logging.getLogger("rag_chatbot.conversation_service")


class ConversationService(BaseService):
    """
    Manages Conversation history, message threads, citations, and persistence in PostgreSQL with tenant isolation.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_or_create_default_user(self, user_id: Optional[uuid.UUID] = None) -> User:
        """Finds user or creates default system user."""
        if user_id:
            res = await self.db.execute(select(User).where(User.id == user_id))
            user = res.scalars().first()
            if user:
                return user

        res = await self.db.execute(select(User).limit(1))
        user = res.scalars().first()
        if not user:
            user = User(
                email="default@ragchatbot.io",
                full_name="Default User",
                hashed_password="default_system_user_placeholder",
            )
            self.db.add(user)
            await self.db.commit()
            await self.db.refresh(user)
        return user

    async def create_conversation(
        self, request: ConversationCreate, user_id: Optional[uuid.UUID] = None
    ) -> ConversationSummary:
        """Creates a new conversation thread."""
        user = await self.get_or_create_default_user(user_id)

        conv = Conversation(
            user_id=user.id,
            title=request.title or "New Conversation",
        )
        self.db.add(conv)
        await self.db.commit()
        await self.db.refresh(conv)

        return ConversationSummary(
            id=conv.id,
            title=conv.title,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            message_count=0,
        )

    async def list_conversations(
        self, user_id: Optional[uuid.UUID] = None, limit: int = 50, skip: int = 0
    ) -> List[ConversationSummary]:
        """Lists conversations sorted by most recently updated for the authenticated user."""
        user = await self.get_or_create_default_user(user_id)

        # Query conversations with count of messages
        query = (
            select(
                Conversation,
                func.count(Message.id).label("message_count"),
            )
            .outerjoin(Message, Conversation.id == Message.conversation_id)
            .where(Conversation.user_id == user.id)
            .group_by(Conversation.id)
            .order_by(Conversation.updated_at.desc())
            .offset(skip)
            .limit(limit)
        )

        result = await self.db.execute(query)
        rows = result.all()

        summaries: List[ConversationSummary] = []
        for conv, count in rows:
            summaries.append(
                ConversationSummary(
                    id=conv.id,
                    title=conv.title,
                    created_at=conv.created_at,
                    updated_at=conv.updated_at,
                    message_count=count,
                )
            )
        return summaries

    async def get_conversation(
        self, conversation_id: uuid.UUID, user_id: Optional[uuid.UUID] = None
    ) -> ConversationDetail:
        """Retrieves complete conversation thread with all ordered messages and citations."""
        query = (
            select(Conversation)
            .where(Conversation.id == conversation_id)
            .options(
                selectinload(Conversation.messages).selectinload(Message.citations),
            )
        )
        if user_id:
            query = query.where(Conversation.user_id == user_id)

        result = await self.db.execute(query)
        conv = result.scalars().first()

        if not conv:
            raise NotFoundException(f"Conversation {conversation_id} not found")

        # Fetch document filenames for citations
        doc_ids = set()
        for msg in conv.messages:
            for cit in msg.citations:
                if cit.document_id:
                    doc_ids.add(cit.document_id)

        doc_map = {}
        if doc_ids:
            doc_query = select(Document).where(Document.id.in_(doc_ids))
            doc_res = await self.db.execute(doc_query)
            for doc in doc_res.scalars().all():
                doc_map[doc.id] = doc.original_filename

        message_items: List[MessageItemResponse] = []
        for msg in conv.messages:
            citations_list: List[CitationItemResponse] = []
            for cit in msg.citations:
                fname = doc_map.get(cit.document_id, "document")
                citations_list.append(
                    CitationItemResponse(
                        id=cit.id,
                        document_id=cit.document_id,
                        chunk_id=cit.chunk_id,
                        filename=fname,
                        similarity_score=cit.similarity_score,
                        cited_text_snippet=cit.cited_text_snippet,
                    )
                )

            message_items.append(
                MessageItemResponse(
                    id=msg.id,
                    conversation_id=msg.conversation_id,
                    role=msg.role,
                    content=msg.content,
                    token_count=msg.token_count,
                    created_at=msg.created_at,
                    sources=citations_list,
                )
            )

        return ConversationDetail(
            id=conv.id,
            title=conv.title,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            messages=message_items,
        )

    async def update_conversation(
        self, conversation_id: uuid.UUID, request: ConversationUpdate, user_id: Optional[uuid.UUID] = None
    ) -> ConversationSummary:
        """Renames a conversation title with tenancy verification."""
        query = select(Conversation).where(Conversation.id == conversation_id)
        if user_id:
            query = query.where(Conversation.user_id == user_id)

        result = await self.db.execute(query)
        conv = result.scalars().first()

        if not conv:
            raise NotFoundException(f"Conversation {conversation_id} not found")

        conv.title = request.title
        await self.db.commit()
        await self.db.refresh(conv)

        return ConversationSummary(
            id=conv.id,
            title=conv.title,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
        )

    async def delete_conversation(
        self, conversation_id: uuid.UUID, user_id: Optional[uuid.UUID] = None
    ) -> None:
        """Deletes a conversation and cascades all messages and citations with tenancy check."""
        query = select(Conversation).where(Conversation.id == conversation_id)
        if user_id:
            query = query.where(Conversation.user_id == user_id)

        result = await self.db.execute(query)
        conv = result.scalars().first()

        if not conv:
            raise NotFoundException(f"Conversation {conversation_id} not found")

        await self.db.delete(conv)
        await self.db.commit()
        logger.info("Deleted conversation %s and associated messages", conversation_id)
