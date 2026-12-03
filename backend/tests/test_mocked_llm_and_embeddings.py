import uuid
from unittest.mock import AsyncMock, MagicMock, patch
import numpy as np
import pytest

from app.services.llm_service import LLMService, LLMGenerationResponse, SourceCitation
from app.services.chat_service import ChatService
from app.services.embedding_service import EmbeddingService
from app.services.retrieval_service import RetrievedChunk, RetrievalResult
from app.schemas.chat import ChatRequest
from app.models.user import User
from app.models.conversation import Conversation


@pytest.mark.anyio
async def test_llm_service_mocked_openai_response():
    """Verify LLMService builds grounded response using mocked OpenAI Responses API without hitting real OpenAI."""
    mock_choice = MagicMock()
    mock_choice.message.content = "According to sales.xlsx, total revenue was $5,000,000 in Q4."

    mock_usage = MagicMock()
    mock_usage.total_tokens = 150

    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    mock_response.usage = mock_usage

    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

    llm_service = LLMService(api_key="mocked-test-key", model="gpt-4o-mini")

    sample_chunks = [
        RetrievedChunk(
            chunk_id=str(uuid.uuid4()),
            document_id=str(uuid.uuid4()),
            filename="sales.xlsx",
            file_type="xlsx",
            text="Total revenue for Q4 reached $5,000,000.",
            page=None,
            sheet="Summary",
            row=10,
            slide=None,
            score=0.95,
            citation_label="sales.xlsx | Sheet: Summary | Row 10",
        )
    ]

    with patch.object(llm_service, "_get_async_client", return_value=mock_client):
        result = await llm_service.generate_answer(
            question="What was the total revenue?",
            retrieved_context="=== Context 1 ===\nTotal revenue for Q4 reached $5,000,000.",
            chunks=sample_chunks,
            conversation_history=[],
        )

        assert isinstance(result, LLMGenerationResponse)
        assert "revenue was $5,000,000" in result.answer
        assert len(result.citations) == 1
        assert result.citations[0].filename == "sales.xlsx"
        assert result.citations[0].sheet == "Summary"
        assert result.citations[0].row == 10
        assert result.total_tokens == 150


@pytest.mark.anyio
async def test_chat_service_full_mocked_flow():
    """Verify ChatService end-to-end flow with mocked Retrieval, LLM, and DB without external network."""
    mock_user = User(
        id=uuid.uuid4(),
        email="tenant@example.com",
        hashed_password="hashed_pw_test",
        is_active=True,
    )

    doc_id = uuid.uuid4()
    mock_retrieval_service = MagicMock()
    retrieved_chunk = RetrievedChunk(
        chunk_id=str(uuid.uuid4()),
        document_id=str(doc_id),
        filename="policies.pdf",
        file_type="pdf",
        text="The credit limit is $50,000 for VIP accounts.",
        page=4,
        sheet=None,
        row=None,
        slide=None,
        score=0.91,
        citation_label="policies.pdf | Page 4",
    )
    mock_retrieval_service.retrieve = AsyncMock(
        return_value=RetrievalResult(
            query="What is the credit limit for VIP accounts?",
            chunks=[retrieved_chunk],
            context_text="[policies.pdf | Page 4] The credit limit is $50,000 for VIP accounts.",
            total_retrieved=1,
            retrieval_time_ms=12.5,
        )
    )

    mock_llm_service = MagicMock()
    mock_llm_service.generate_answer = AsyncMock(
        return_value=LLMGenerationResponse(
            answer="The credit limit for VIP accounts is $50,000.",
            citations=[
                SourceCitation(
                    document_id=retrieved_chunk.document_id,
                    chunk_id=retrieved_chunk.chunk_id,
                    filename="policies.pdf",
                    citation_label="policies.pdf | Page 4",
                    page=4,
                    sheet=None,
                    row=None,
                    slide=None,
                    score=0.91,
                )
            ],
            model="gpt-4o-mini",
            total_tokens=85,
        )
    )

    mock_db = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    mock_db.add = MagicMock()

    mock_execute_res = MagicMock()
    mock_execute_res.scalars.return_value.all.return_value = []
    mock_db.execute = AsyncMock(return_value=mock_execute_res)

    mock_conv = Conversation(
        id=uuid.uuid4(),
        user_id=mock_user.id,
        title="Credit Policy Question",
    )
    mock_conv.messages = []

    chat_service = ChatService(
        db=mock_db,
        retrieval_service=mock_retrieval_service,
        llm_service=mock_llm_service,
    )

    request = ChatRequest(
        question="What is the credit limit for VIP accounts?",
        conversation_id=mock_conv.id,
    )

    with patch.object(
        chat_service,
        "get_or_create_default_user",
        new=AsyncMock(return_value=mock_user),
    ), patch.object(
        chat_service,
        "get_or_create_conversation",
        new=AsyncMock(return_value=mock_conv),
    ):
        response = await chat_service.chat(
            request=request,
            user_id=mock_user.id,
        )

        assert response.answer == "The credit limit for VIP accounts is $50,000."
        assert len(response.sources) == 1
        assert response.sources[0].filename == "policies.pdf"
        assert response.sources[0].page == 4
        assert response.sources[0].score == 0.91


@pytest.mark.anyio
async def test_chat_service_requires_upload_and_selection_when_empty_list():
    """Verify ChatService prompts upload when no docs exist and selection when docs exist but document_ids is []."""
    mock_user = User(
        id=uuid.uuid4(),
        email="tenant@example.com",
        hashed_password="hashed_pw_test",
        is_active=True,
    )
    mock_conv = Conversation(
        id=uuid.uuid4(),
        user_id=mock_user.id,
        title="No File Guard",
    )
    mock_conv.messages = []

    mock_retrieval_service = MagicMock()
    mock_retrieval_service.retrieve = AsyncMock()
    mock_llm_service = MagicMock()
    mock_llm_service.generate_answer = AsyncMock()

    mock_db = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()
    mock_db.add = MagicMock()

    mock_empty_res = MagicMock()
    mock_empty_res.scalars.return_value.all.return_value = []
    mock_empty_res.scalars.return_value.first.return_value = None

    mock_has_doc_res = MagicMock()
    mock_has_doc_res.scalars.return_value.all.return_value = []
    mock_has_doc_res.scalars.return_value.first.return_value = uuid.uuid4()

    chat_service = ChatService(
        db=mock_db,
        retrieval_service=mock_retrieval_service,
        llm_service=mock_llm_service,
    )

    with patch.object(
        chat_service,
        "get_or_create_default_user",
        new=AsyncMock(return_value=mock_user),
    ), patch.object(
        chat_service,
        "get_or_create_conversation",
        new=AsyncMock(return_value=mock_conv),
    ):
        # 1. No documents uploaded -> "Please upload your file."
        mock_db.execute = AsyncMock(return_value=mock_empty_res)
        resp_no_upload = await chat_service.chat(
            request=ChatRequest(question="What is in my resume?", document_ids=[]),
            user_id=mock_user.id,
        )
        assert resp_no_upload.answer == "Please upload your file."
        assert resp_no_upload.sources == []

        # 2. Documents uploaded, none selected -> "Please select your file."
        mock_db.execute = AsyncMock(side_effect=[mock_empty_res, mock_has_doc_res])
        resp_no_select = await chat_service.chat(
            request=ChatRequest(question="What is in my resume?", document_ids=[]),
            user_id=mock_user.id,
        )
        assert resp_no_select.answer == "Please select your file."
        assert resp_no_select.sources == []

        mock_retrieval_service.retrieve.assert_not_called()
        mock_llm_service.generate_answer.assert_not_called()


def test_embedding_service_mocked_transformer():
    """Verify EmbeddingService produces normalized 1024-d vectors with mocked SentenceTransformer."""
    mock_model = MagicMock()
    # Mock numpy array output with 1024 dimensions
    mock_vector = np.array([0.03125] * 1024, dtype=np.float32)
    mock_model.encode.return_value = mock_vector

    with patch.object(EmbeddingService, "_ensure_model_loaded"):
        embedding_service = EmbeddingService(model_name="BAAI/bge-m3")
        EmbeddingService._model = mock_model

        vec = embedding_service.embed_query("Test search query")
        assert len(vec) == 1024
        assert isinstance(vec, list)
        assert isinstance(vec[0], float)
