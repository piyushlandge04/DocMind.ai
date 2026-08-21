import io
import uuid
from unittest.mock import AsyncMock, MagicMock, patch
from httpx import ASGITransport, AsyncClient
import pandas as pd
import pytest
from sqlalchemy import select
from app.db.session import get_db_context
from app.main import app
from app.models.conversation import Conversation, Message, MessageCitation
from app.services.embedding_service import EmbeddingService
from app.services.llm_service import LLMService


class MockEmbeddingService(EmbeddingService):
    def __init__(self):
        self.model_name = "mock-bge-m3"
        self.dimension = 1024
        self.device = "cpu"
        self.batch_size = 32
        self.normalize = True

    def embed_query(self, query: str):
        v = [0.0] * 1024
        if "revenue" in query.lower() or "sales" in query.lower():
            v[0] = 1.0
        else:
            v[1] = 1.0
        return v

    def embed_chunks(self, texts, batch_size=None):
        return [self.embed_query(t) for t in texts]


@pytest.fixture
def mock_embedding_and_llm(monkeypatch):
    """Mocks embedding service and OpenAI client for deterministic chat testing."""
    mock_emb = MockEmbeddingService()
    monkeypatch.setattr(EmbeddingService, "get_instance", lambda: mock_emb)

    # Mock OpenAI Async Client
    mock_choice = MagicMock()
    mock_choice.message.content = "According to the financial records, total Q2 revenue was $1,500,000 [sales.xlsx | Sheet: Sales | Row: 15]."
    mock_usage = MagicMock()
    mock_usage.total_tokens = 110

    mock_completion = MagicMock()
    mock_completion.choices = [mock_choice]
    mock_completion.usage = mock_usage

    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(return_value=mock_completion)

    monkeypatch.setattr(LLMService, "_get_async_client", lambda self: mock_client)
    return mock_emb


@pytest.mark.anyio
async def test_full_rag_chat_endpoint_lifecycle(mock_embedding_and_llm):
    """
    Tests complete RAG Chatbot flow:
    1. Upload & ingest Excel document
    2. POST /api/v1/chat asking for total revenue
    3. Verify response schema, answer text, and source citations (sheet, row, score)
    4. Send follow-up message on same conversation thread
    5. Verify PostgreSQL persistence of Conversation, Messages, and MessageCitations
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Step 1: Upload and Ingest Excel File
        excel_stream = io.BytesIO()
        with pd.ExcelWriter(excel_stream, engine="openpyxl") as writer:
            df = pd.DataFrame({
                "Product": ["Cloud Platform", "Support SLA"],
                "Q2_Revenue": [1200000, 300000],
            })
            df.to_excel(writer, sheet_name="Sales", index=False)
        excel_stream.seek(0)

        upload_resp = await client.post(
            "/api/v1/documents/upload",
            files={"files": ("sales.xlsx", excel_stream.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
        assert upload_resp.status_code == 201
        doc_id = upload_resp.json()["document_id"]

        # Process document
        proc_resp = await client.post(f"/api/v1/documents/{doc_id}/process")
        assert proc_resp.status_code == 200
        assert proc_resp.json()["status"] == "completed"

        # Step 2: First Chat Query (New Conversation)
        chat_resp = await client.post(
            "/api/v1/chat",
            json={"question": "What was the total revenue in Q2?"},
        )
        assert chat_resp.status_code == 200
        chat_data = chat_resp.json()

        assert "conversation_id" in chat_data
        conv_id = chat_data["conversation_id"]
        assert "According to the financial records" in chat_data["answer"]
        assert len(chat_data["sources"]) >= 1

        top_source = chat_data["sources"][0]
        assert top_source["filename"] == "sales.xlsx"
        assert top_source["sheet"] == "Sales"
        assert "score" in top_source

        # Step 3: Follow-up Chat Query on Same Thread
        follow_up_resp = await client.post(
            "/api/v1/chat",
            json={
                "conversation_id": conv_id,
                "question": "Can you break that down by product?",
            },
        )
        assert follow_up_resp.status_code == 200
        follow_up_data = follow_up_resp.json()
        assert follow_up_data["conversation_id"] == conv_id

        # Step 4: Verify Database Persistence
        async with get_db_context() as db_session:
            # Check conversation
            conv_res = await db_session.execute(
                select(Conversation).where(Conversation.id == uuid.UUID(conv_id))
            )
            conv = conv_res.scalars().first()
            assert conv is not None

            # Check messages (2 user + 2 assistant = 4 messages)
            msg_res = await db_session.execute(
                select(Message).where(Message.conversation_id == uuid.UUID(conv_id)).order_by(Message.created_at.asc())
            )
            messages = msg_res.scalars().all()
            assert len(messages) == 4
            assert messages[0].content == "What was the total revenue in Q2?"
            assert messages[1].content == chat_data["answer"]
            assert messages[2].content == "Can you break that down by product?"

            # Check citations
            cit_res = await db_session.execute(
                select(MessageCitation).where(MessageCitation.message_id == messages[1].id)
            )
            citations = cit_res.scalars().all()
            assert len(citations) >= 1
            assert citations[0].similarity_score > 0.0


@pytest.mark.anyio
async def test_chat_empty_question_validation():
    """Verify empty question fails with 422 Unprocessable Entity."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/api/v1/chat", json={"question": ""})
        assert resp.status_code == 422
