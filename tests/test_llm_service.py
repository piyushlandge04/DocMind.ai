from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from app.core.exceptions import BadRequestException
from app.services.llm_service import LLMService, SourceCitation
from app.services.retrieval_service import RetrievedChunk


def test_build_prompt_messages():
    """Verify conversational system prompt, context block, and conversation history."""
    llm = LLMService(api_key="sk-mock-key")
    messages = llm._build_prompt_messages(
        question="What is the refund policy?",
        retrieved_context="--- [SOURCE 1: terms.pdf | Page 3] ---\nRefunds are processed within 14 business days.",
        conversation_history=[{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello! How can I help?"}],
    )

    assert len(messages) == 4
    assert messages[0]["role"] == "system"
    assert "DocMind.AI" in messages[0]["content"]
    assert "CORE CONVERSATIONAL PRINCIPLES" in messages[0]["content"]
    assert messages[1]["role"] == "user"
    assert messages[1]["content"] == "Hi"
    assert messages[2]["role"] == "assistant"
    assert messages[3]["role"] == "user"
    assert "=== FILE CONTEXT & DATA ===" in messages[3]["content"]
    assert "Refunds are processed within 14 business days." in messages[3]["content"]
    assert "What is the refund policy?" in messages[3]["content"]


@pytest.mark.anyio
async def test_generate_answer_grounded_response():
    """Verify grounded answer generation and source citation mapping."""
    llm = LLMService(api_key="sk-mock-key")

    mock_choice = MagicMock()
    mock_choice.message.content = "Refunds are issued within 14 business days [terms.pdf | Page 3]."
    mock_usage = MagicMock()
    mock_usage.total_tokens = 142

    mock_completion = MagicMock()
    mock_completion.choices = [mock_choice]
    mock_completion.usage = mock_usage

    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(return_value=mock_completion)

    sample_chunks = [
        RetrievedChunk(
            chunk_id="chunk-123",
            document_id="doc-456",
            score=0.88,
            text="Refunds are processed within 14 business days.",
            filename="terms.pdf",
            file_type="pdf",
            page=3,
            citation_label="terms.pdf | Page 3",
        )
    ]

    with patch.object(llm, "_get_async_client", return_value=mock_client):
        response = await llm.generate_answer(
            question="What is the refund policy?",
            retrieved_context="Refunds are processed within 14 business days.",
            chunks=sample_chunks,
        )

        assert "Refunds are issued within 14 business days" in response.answer
        assert len(response.citations) == 1
        cit = response.citations[0]
        assert cit.filename == "terms.pdf"
        assert cit.page == 3
        assert cit.score == 0.88
        assert response.total_tokens == 142


@pytest.mark.anyio
async def test_empty_question_raises_bad_request():
    """Verify empty question raises BadRequestException."""
    llm = LLMService(api_key="sk-mock-key")
    with pytest.raises(BadRequestException):
        await llm.generate_answer(question="", retrieved_context="Some context")
