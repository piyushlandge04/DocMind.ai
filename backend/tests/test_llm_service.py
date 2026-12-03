from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from app.core.exceptions import BadRequestException
from app.services.llm_service import LLMService, SourceCitation
from app.services.retrieval_service import RetrievedChunk


def test_build_prompt_messages():
    """Verify system prompt grounding instructions, context block, and conversation history."""
    llm = LLMService(api_key="sk-mock-key")
    messages = llm._build_prompt_messages(
        question="What is the refund policy?",
        retrieved_context="--- [SOURCE 1: terms.pdf | Page 3] ---\nRefunds are processed within 14 business days.",
        conversation_history=[{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello! How can I help?"}],
    )

    assert len(messages) == 4
    assert messages[0]["role"] == "system"
    assert "STRICT GROUNDING RULES" in messages[0]["content"]
    assert messages[1]["role"] == "user"
    assert messages[1]["content"] == "Hi"
    assert messages[2]["role"] == "assistant"
    assert messages[3]["role"] == "user"
    assert "=== DOCUMENT CONTEXT ===" in messages[3]["content"]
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
        assert "Source - (terms.pdf)" in response.answer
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


@pytest.mark.anyio
async def test_gemini_model_fallback_on_503_and_empty_content():
    """Verify LLMService fails over cleanly to backup Gemini models on 503 or empty response."""
    llm = LLMService(api_key="AQ.test-gemini-key", model="gemini-3-flash-preview")

    empty_choice = MagicMock()
    empty_choice.message.content = ""
    empty_resp = MagicMock()
    empty_resp.choices = [empty_choice]

    ok_choice = MagicMock()
    ok_choice.message.content = "Recovered response from fallback model."
    ok_usage = MagicMock()
    ok_usage.total_tokens = 42
    ok_resp = MagicMock()
    ok_resp.choices = [ok_choice]
    ok_resp.usage = ok_usage

    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(
        side_effect=[RuntimeError("503 UNAVAILABLE"), empty_resp, ok_resp]
    )

    with patch.object(llm, "_get_async_client", return_value=mock_client):
        res = await llm.generate_answer(
            question="Summarize this.",
            retrieved_context="Sample document text.",
            chunks=[],
        )
        assert res.answer == "Recovered response from fallback model."
        assert res.model == "gemini-flash-lite-latest"
        assert res.total_tokens == 42


def test_hybrid_rerank_and_followup_query_enrichment():
    """Verify lexical overlap boosts exact keyword hits, deduplicates text, and enriches follow-ups."""
    from app.services.retrieval_service import RetrievalService
    from app.services.vector_store.search import VectorSearchResult
    from app.services.chat_service import ChatService

    hits = [
        VectorSearchResult(
            chunk_id="c1",
            document_id="d1",
            score=0.72,
            text="General company overview and team structure.",
            filename="notes.pdf",
            file_type="pdf",
        ),
        VectorSearchResult(
            chunk_id="c2",
            document_id="d1",
            score=0.70,
            text="Piyush Landge completed an AI Project internship at Applogix Solutions.",
            filename="cert.pdf",
            file_type="pdf",
        ),
        VectorSearchResult(
            chunk_id="c3",
            document_id="d1",
            score=0.69,
            text="Piyush   Landge completed an AI Project internship at Applogix Solutions.",
            filename="cert.pdf",
            file_type="pdf",
        ),
    ]

    reranked = RetrievalService._rerank_and_deduplicate("Piyush Applogix internship", hits, limit=5)
    assert len(reranked) == 2
    assert reranked[0].chunk_id == "c2"
    assert reranked[0].score > reranked[1].score

    enriched = ChatService._build_retrieval_query(
        "When was that?",
        [{"role": "user", "content": "Tell me about Piyush Landge certificate"}],
    )
    assert "Piyush Landge certificate" in enriched
    assert "When was that?" in enriched
