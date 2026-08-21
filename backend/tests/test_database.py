import uuid
import pytest
from sqlalchemy import select
from app.config.settings import settings
from app.db.base import Base, TimestampMixin, UUIDMixin
from app.db.database import check_database_connection, engine
from app.db.session import async_session_factory, get_db
from app.models.conversation import Conversation, Message, MessageCitation, MessageRole
from app.models.document import Document, DocumentChunk, DocumentStatus, FileType
from app.models.user import User


def test_engine_pool_configuration():
    """Verify connection pool configuration on the SQLAlchemy async engine."""
    assert engine.pool.size() == settings.DB_POOL_SIZE
    assert engine.pool._max_overflow == settings.DB_MAX_OVERFLOW
    assert engine.url.drivername == "postgresql+psycopg"


def test_declarative_base_and_mixins():
    """Verify Declarative Base and mixins are properly defined."""
    assert hasattr(Base, "metadata")
    assert hasattr(UUIDMixin, "id")
    assert hasattr(TimestampMixin, "created_at")
    assert hasattr(TimestampMixin, "updated_at")


def test_get_db_generator():
    """Verify get_db is an async generator for FastAPI dependency injection."""
    gen = get_db()
    assert hasattr(gen, "__aiter__")
    assert hasattr(gen, "__anext__")


@pytest.mark.anyio
async def test_full_rag_schema_crud_and_cascades():
    """Tests end-to-end relational CRUD, foreign key cascades, and JSONB fields in PostgreSQL."""
    async with async_session_factory() as session:
        # 1. Create a User
        test_email = f"test_{uuid.uuid4().hex[:8]}@example.com"
        user = User(
            email=test_email,
            hashed_password="hashed_secure_password",
            full_name="Test User",
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        assert user.id is not None

        # 2. Create a Document
        doc = Document(
            user_id=user.id,
            filename=f"{uuid.uuid4()}_financial_report.pdf",
            original_filename="financial_report.pdf",
            file_type=FileType.PDF,
            mime_type="application/pdf",
            file_size=1048576,
            storage_path="/storage/docs/financial_report.pdf",
            status=DocumentStatus.COMPLETED,
            page_count=12,
            file_metadata={"author": "Finance Dept", "tables_detected": 4},
        )
        session.add(doc)
        await session.commit()
        await session.refresh(doc)
        assert doc.id is not None
        assert doc.file_metadata["tables_detected"] == 4

        # 3. Create a DocumentChunk
        chunk = DocumentChunk(
            document_id=doc.id,
            chunk_index=0,
            qdrant_point_id=uuid.uuid4(),
            content="Q2 2026 total revenue reached $4.5 million.",
            token_count=12,
            chunk_metadata={"page_number": 2, "section": "Executive Summary"},
        )
        session.add(chunk)
        await session.commit()
        await session.refresh(chunk)
        assert chunk.id is not None

        # 4. Create a Conversation & Message
        conv = Conversation(
            user_id=user.id,
            title="Revenue Inquiry",
        )
        session.add(conv)
        await session.commit()
        await session.refresh(conv)

        msg = Message(
            conversation_id=conv.id,
            role=MessageRole.ASSISTANT,
            content="The Q2 2026 revenue was $4.5M according to page 2.",
            token_count=15,
        )
        session.add(msg)
        await session.commit()
        await session.refresh(msg)

        # 5. Create a MessageCitation
        citation = MessageCitation(
            message_id=msg.id,
            document_id=doc.id,
            chunk_id=chunk.id,
            similarity_score=0.92,
            cited_text_snippet="total revenue reached $4.5 million.",
        )
        session.add(citation)
        await session.commit()
        await session.refresh(citation)
        assert citation.id is not None

        # 6. Test Cascading Delete (Deleting User deletes Documents, Chunks, and Conversations)
        await session.delete(user)
        await session.commit()

        # Verify Document, Chunk, and Conversation were cascade-deleted
        doc_check = await session.get(Document, doc.id)
        assert doc_check is None

        chunk_check = await session.get(DocumentChunk, chunk.id)
        assert chunk_check is None

        conv_check = await session.get(Conversation, conv.id)
        assert conv_check is None
