import logging
import re
from typing import Any, Dict, List, Optional
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.core.exceptions import AppException, NotFoundException
from app.models.conversation import Conversation, Message, MessageCitation, MessageRole
from app.models.document import Document, DocumentStatus, FileType
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse, ChatSourceItem
from app.services.base import BaseService
from app.services.llm_service import LLMService
from app.services.retrieval_service import RetrievalService
from app.services.structured_analysis import QuestionIntent, StructuredDataService

logger = logging.getLogger("rag_chatbot.chat")


class ChatService(BaseService):
    """
    Production Hybrid RAG & Structured Data Chat Service:
    Coordinates:
    - User Query Intent Classification
    - Semantic Document RAG (Vector Search)
    - Deterministic Safe Tabular Data Analysis (Pandas)
    - Grounded LLM Generation & PostgreSQL History Logging
    """

    def __init__(
        self,
        db: AsyncSession,
        retrieval_service: Optional[RetrievalService] = None,
        llm_service: Optional[LLMService] = None,
        structured_service: Optional[StructuredDataService] = None,
    ):
        self.db = db
        self.retrieval_service = retrieval_service or RetrievalService()
        self.llm_service = llm_service or LLMService()
        self.structured_service = structured_service or StructuredDataService()

    @staticmethod
    def _build_retrieval_query(question: str, history: List[Dict[str, str]]) -> str:
        """
        Enriches short or pronoun-dependent follow-up questions with the prior user turn
        so semantic vector retrieval preserves conversational context.
        """
        clean_q = question.strip()
        if not history:
            return clean_q

        words = clean_q.lower().split()
        pronouns = {"it", "its", "he", "him", "his", "she", "her", "they", "them", "their", "that", "this", "those", "these", "more", "else"}
        is_followup = len(words) <= 7 or any(w.strip("?.!,:") in pronouns for w in words)
        if not is_followup:
            return clean_q

        prior_user_msgs = [m["content"].strip() for m in history if m.get("role") == "user" and m.get("content")]
        if not prior_user_msgs:
            return clean_q

        last_user_q = prior_user_msgs[-1]
        if last_user_q.lower() == clean_q.lower():
            return clean_q

        return f"{last_user_q} {clean_q}"[:500]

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

    async def get_or_create_conversation(
        self,
        conversation_id: Optional[uuid.UUID] = None,
        title_hint: str = "New Conversation",
        user_id: Optional[uuid.UUID] = None,
    ) -> Conversation:
        """Retrieves existing conversation or creates a new conversation thread."""
        user = await self.get_or_create_default_user(user_id)

        if conversation_id:
            res = await self.db.execute(
                select(Conversation)
                .options(selectinload(Conversation.messages))
                .where(Conversation.id == conversation_id)
            )
            conv = res.scalars().first()
            if conv:
                return conv
            logger.info(f"Conversation {conversation_id} not found; creating new thread.")

        clean_title = (title_hint.strip()[:60] + "...") if len(title_hint.strip()) > 60 else title_hint.strip()
        new_conv = Conversation(
            id=conversation_id or uuid.uuid4(),
            user_id=user.id,
            title=clean_title or "New Conversation",
        )
        self.db.add(new_conv)
        await self.db.commit()
        await self.db.refresh(new_conv)
        return new_conv

    async def chat(
        self,
        request: ChatRequest,
        user_id: Optional[uuid.UUID] = None,
    ) -> ChatResponse:
        """
        Executes hybrid conversational RAG / Tabular analysis.
        """
        # 1. Resolve User and Conversation Thread
        user = await self.get_or_create_default_user(user_id)
        conversation = await self.get_or_create_conversation(
            conversation_id=request.conversation_id,
            title_hint=request.question,
            user_id=user.id,
        )

        # 2. Extract Prior History
        res = await self.db.execute(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at.asc())
        )
        existing_messages = res.scalars().all()
        history: List[Dict[str, str]] = [
            {"role": msg.role.value if hasattr(msg.role, "value") else str(msg.role), "content": msg.content}
            for msg in existing_messages
        ]

        # 3. Save User Message in DB
        user_msg = Message(
            conversation_id=conversation.id,
            role=MessageRole.USER,
            content=request.question.strip(),
        )
        self.db.add(user_msg)
        await self.db.commit()

        # Guard: if caller explicitly passed an empty document_ids list, check if user has any files
        if request.document_ids is not None and len(request.document_ids) == 0:
            has_docs_res = await self.db.execute(
                select(Document.id)
                .where(
                    Document.status == DocumentStatus.COMPLETED,
                    Document.user_id == user.id,
                )
                .limit(1)
            )
            has_uploaded_file = has_docs_res.scalars().first() is not None
            guard_answer = "Please select your file." if has_uploaded_file else "Please upload your file."
            assistant_msg = Message(
                conversation_id=conversation.id,
                role=MessageRole.ASSISTANT,
                content=guard_answer,
                token_count=0,
            )
            self.db.add(assistant_msg)
            await self.db.commit()
            await self.db.refresh(assistant_msg)
            return ChatResponse(
                conversation_id=conversation.id,
                answer=guard_answer,
                sources=[],
            )

        # 4. Identify Available Uploaded Documents belonging strictly to this user
        doc_query = select(Document).where(
            Document.status == DocumentStatus.COMPLETED,
            Document.user_id == user.id,
        )
        if request.document_ids:
            doc_query = doc_query.where(Document.id.in_(request.document_ids))
        doc_res = await self.db.execute(doc_query)
        active_docs = doc_res.scalars().all()

        available_file_types = [
            doc.file_type.value if hasattr(doc.file_type, "value") else str(doc.file_type)
            for doc in active_docs
        ]

        # 5. Classify Query Intent
        intent = self.structured_service.classify_intent(
            question=request.question,
            available_file_types=available_file_types,
        )

        tabular_docs = [
            doc for doc in active_docs
            if (doc.file_type.value if hasattr(doc.file_type, "value") else str(doc.file_type)) in ("xlsx", "xls", "csv")
        ]
        non_tabular_docs = [doc for doc in active_docs if doc not in tabular_docs]

        structured_context = ""
        structured_sources: List[ChatSourceItem] = []
        retrieval_chunks: List[Any] = []
        combined_context = ""

        # Branch A: Casual Greeting or General Knowledge (no documents needed)
        if intent in (QuestionIntent.GREETING, QuestionIntent.GENERAL_KNOWLEDGE) and not request.document_ids:
            logger.info(f"Direct conversational query intent '{intent.value}': '{request.question}'")
            llm_response = await self.llm_service.generate_answer(
                question=request.question,
                retrieved_context="",
                chunks=[],
                conversation_history=history,
            )

        # Branch B: Document / Dataset Overview ("What is in this file?", "Summarize dataset")
        elif intent == QuestionIntent.DOCUMENT_OVERVIEW and active_docs:
            logger.info(f"Document Overview intent for files: {[d.original_filename for d in active_docs]}")
            if tabular_docs:
                for t_doc in tabular_docs:
                    analysis_res = await self.structured_service.analyze_file(
                        storage_path=t_doc.storage_path,
                        filename=t_doc.original_filename,
                        question=request.question,
                        conversation_history=history,
                    )
                    if analysis_res.success:
                        structured_context += (
                            f"\n=== DATASET SCHEMA & PROFILE (Source: {analysis_res.source_filename}) ===\n"
                            f"{analysis_res.formatted_summary}\n"
                        )
                        structured_sources.append(
                            ChatSourceItem(
                                document_id=str(t_doc.id),
                                filename=analysis_res.source_filename,
                                sheet=analysis_res.source_sheet,
                                score=1.0,
                            )
                        )

            if non_tabular_docs:
                non_tab_ids = [d.id for d in non_tabular_docs] if tabular_docs else request.document_ids
                if hasattr(self.retrieval_service, "retrieve_overview"):
                    retrieval_res = await self.retrieval_service.retrieve_overview(
                        query=request.question,
                        limit=max(request.top_k or 0, 16),
                        document_ids=non_tab_ids,
                        user_id=user.id,
                    )
                else:
                    retrieval_res = await self.retrieval_service.retrieve(
                        query=request.question,
                        top_k=max(request.top_k or 0, 8),
                        document_ids=non_tab_ids,
                        user_id=user.id,
                    )
                structured_context += "\n" + retrieval_res.context_text if structured_context else retrieval_res.context_text
                retrieval_chunks = retrieval_res.chunks

            llm_response = await self.llm_service.generate_answer(
                question=request.question,
                retrieved_context=structured_context,
                chunks=retrieval_chunks,
                conversation_history=history,
            )

        # Branch C: Tabular Structured Data Analysis (Math, Aggregations, Top-N, Filtering)
        elif intent == QuestionIntent.STRUCTURED_ANALYSIS and tabular_docs:
            logger.info(f"Query routed to Structured Data Analysis engine: '{request.question}'")
            for t_doc in tabular_docs:
                analysis_res = await self.structured_service.analyze_file(
                    storage_path=t_doc.storage_path,
                    filename=t_doc.original_filename,
                    question=request.question,
                    conversation_history=history,
                )
                if analysis_res.success:
                    structured_context += (
                        f"\n=== STRUCTURED DATA CALCULATION RESULT (Source: {analysis_res.source_filename}) ===\n"
                        f"{analysis_res.formatted_summary}\n"
                    )
                    structured_sources.append(
                        ChatSourceItem(
                            document_id=str(t_doc.id),
                            filename=analysis_res.source_filename,
                            sheet=analysis_res.source_sheet,
                            score=1.0,
                        )
                    )

            # Hybrid augmentation: also check non-tabular documents or fall back if structured yielded nothing
            if non_tabular_docs or not structured_context.strip():
                target_doc_ids = [d.id for d in non_tabular_docs] if (structured_context.strip() and non_tabular_docs) else request.document_ids
                retrieval_query = self._build_retrieval_query(request.question, history)
                retrieval_res = await self.retrieval_service.retrieve(
                    query=retrieval_query,
                    top_k=request.top_k,
                    document_ids=target_doc_ids,
                    user_id=user.id,
                )
                retrieval_chunks = retrieval_res.chunks
                if retrieval_res.chunks:
                    structured_context += (
                        f"\n=== DOCUMENT CONTEXT ===\n{retrieval_res.context_text}"
                        if structured_context.strip()
                        else retrieval_res.context_text
                    )

            llm_response = await self.llm_service.generate_answer(
                question=request.question,
                retrieved_context=structured_context,
                chunks=retrieval_chunks,
                conversation_history=history,
            )

        # Branch D: Standard Semantic Document RAG (PDF, DOCX, TXT, or fallback)
        else:
            retrieval_query = self._build_retrieval_query(request.question, history)
            retrieval_res = await self.retrieval_service.retrieve(
                query=retrieval_query,
                top_k=request.top_k,
                document_ids=request.document_ids,
                user_id=user.id,
            )
            retrieval_chunks = retrieval_res.chunks
            combined_context = retrieval_res.context_text

            llm_response = await self.llm_service.generate_answer(
                question=request.question,
                retrieved_context=combined_context,
                chunks=retrieval_res.chunks,
                conversation_history=history,
            )

        # 9. Format & Deduplicate Source Citations (omit sources if info was not found)
        answer_lower = llm_response.answer.strip().lower()
        is_not_found = answer_lower.startswith("i could not find this information in the provided document")
        sources: List[ChatSourceItem] = []
        if not is_not_found:
            seen_sources: Dict[tuple, ChatSourceItem] = {}
            for item in list(structured_sources) + [
                ChatSourceItem(
                    document_id=chunk.document_id,
                    filename=chunk.filename,
                    page=chunk.page,
                    sheet=chunk.sheet,
                    row=chunk.row,
                    slide=chunk.slide,
                    score=round(chunk.score, 4),
                )
                for chunk in retrieval_chunks
            ]:
                key = (item.document_id, item.filename, item.page, item.sheet, item.row, item.slide)
                existing = seen_sources.get(key)
                if not existing or (item.score or 0.0) > (existing.score or 0.0):
                    seen_sources[key] = item
            sources = list(seen_sources.values())

        # 10. Save Assistant Message & Citations
        assistant_msg = Message(
            conversation_id=conversation.id,
            role=MessageRole.ASSISTANT,
            content=llm_response.answer,
            token_count=llm_response.total_tokens,
        )
        self.db.add(assistant_msg)
        await self.db.commit()
        await self.db.refresh(assistant_msg)

        # Link citations to database
        for src in sources:
            citation_doc_id = None
            if src.document_id:
                try:
                    citation_doc_id = uuid.UUID(src.document_id)
                except ValueError:
                    pass

            citation = MessageCitation(
                message_id=assistant_msg.id,
                document_id=citation_doc_id,
                similarity_score=src.score or 1.0,
                cited_text_snippet=f"Source: {src.filename}"
                + (f" | Sheet: {src.sheet}" if src.sheet else "")
                + (f" | Row: {src.row}" if src.row is not None else "")
                + (f" | Page: {src.page}" if src.page is not None else ""),
            )
            self.db.add(citation)
        await self.db.commit()

        return ChatResponse(
            conversation_id=conversation.id,
            answer=llm_response.answer,
            sources=sources,
        )
