import logging
from typing import Any, AsyncGenerator, Dict, List, Optional
from openai import AsyncOpenAI, OpenAI
from pydantic import BaseModel, ConfigDict, Field
from app.config.settings import settings
from app.core.exceptions import AppException, BadRequestException
from app.services.base import BaseService
from app.services.retrieval_service import RetrievedChunk

logger = logging.getLogger("rag_chatbot.llm")


class SourceCitation(BaseModel):
    """Structured citation reference returned with answer."""

    document_id: str
    chunk_id: str
    filename: str
    citation_label: str
    page: Optional[int] = None
    sheet: Optional[str] = None
    row: Optional[int] = None
    slide: Optional[int] = None
    score: float

    model_config = ConfigDict(from_attributes=True)


class LLMGenerationResponse(BaseModel):
    """Complete structured LLM answer with source citations."""

    answer: str
    citations: List[SourceCitation]
    model: str
    total_tokens: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class LLMService(BaseService):
    """
    Production-ready LLM Generation Service using OpenAI/Gemini API
    with conversational grounding, natural tone, and source citation extraction.
    """

    SYSTEM_PROMPT = """You are DocMind.AI, an intelligent, conversational AI assistant with direct access to the user's uploaded files and datasets.

CORE CONVERSATIONAL PRINCIPLES:
1. Speak naturally, intelligently, directly, and conversationally. Act like a sharp colleague who has read the files.
2. NEVER use robotic, generic RAG boilerplate phrases such as:
   - "Based on the provided documents..."
   - "According to the provided context..."
   - "Based on the retrieved information..."
   - "The provided documents indicate..."
   - "I could not find information regarding..."
   - "The answer to your question is..."
   - "As an AI assistant..."
3. Tone & Intent Adaptation:
   - Greetings ("Hi", "Hello"): Respond warmly and conversationally without mentioning documents (e.g. "Hey! What would you like to explore?").
   - General Knowledge ("What is RAG?", "What can you do?"): Answer clearly, concisely, and directly.
   - File Overview ("What is in this file?"): Provide a clean, structured summary with file type, record count, and key fields.
   - Dataset & Document Q&A: Give the direct answer immediately (e.g. "ABC Ltd. has the highest credit limit at $120,000." or "342 passengers survived (approx. 38.4%).").
   - Structured Calculations: When calculation results or tables are provided below, treat them as ground truth and format them clearly.
   - Missing Data: If information is genuinely not in the file, state it naturally: "I couldn't find a credit-limit field in this dataset." or "I don't see that information in the uploaded documents."
   - Follow-up Questions: Maintain conversational context seamlessly across turns.
4. Response Formatting:
   - Concise for simple questions (1-3 sentences).
   - Use bullets for lists and markdown tables for comparisons or multi-column data when helpful.
   - Never invent or fabricate figures, filenames, or numbers.
"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: str = settings.LLM_MODEL,
        temperature: float = settings.LLM_TEMPERATURE,
        max_tokens: int = settings.LLM_MAX_TOKENS,
    ):
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.base_url = base_url or settings.OPENAI_BASE_URL

        # Auto-detect OpenRouter keys
        if self.api_key and self.api_key.startswith("sk-or-v1-"):
            if not self.base_url:
                self.base_url = "https://openrouter.ai/api/v1"

        # Auto-detect Google AI / Gemini keys (start with "AQ.")
        if self.api_key and self.api_key.startswith("AQ."):
            if not self.base_url:
                self.base_url = "https://generativelanguage.googleapis.com/v1beta/openai/"

        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

        self._async_client: Optional[AsyncOpenAI] = None
        self._sync_client: Optional[OpenAI] = None

    def _get_async_client(self) -> AsyncOpenAI:
        """Lazy initialization of AsyncOpenAI client."""
        if self._async_client is None:
            if not self.api_key:
                raise AppException("OPENAI_API_KEY environment variable is not configured.")
            import httpx
            default_headers = {}
            if self.base_url and "openrouter.ai" in self.base_url:
                default_headers = {
                    "HTTP-Referer": "http://localhost:3000",
                    "X-Title": "DocMind.AI",
                }
            # Google AI / Gemini endpoint does not need extra headers beyond the key
            self._async_client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
                default_headers=default_headers if default_headers else None,
                http_client=httpx.AsyncClient(timeout=60.0),
            )
        return self._async_client

    def _build_prompt_messages(
        self,
        question: str,
        retrieved_context: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> List[Dict[str, str]]:
        """Constructs the system prompt, history, and grounded user message."""
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": self.SYSTEM_PROMPT}
        ]

        # Append prior conversation history if present (up to last 10 messages)
        if conversation_history:
            for msg in conversation_history[-10:]:
                if msg.get("role") in ("user", "assistant", "system") and msg.get("content"):
                    messages.append({"role": msg["role"], "content": msg["content"]})

        # Append Grounded User Prompt
        if retrieved_context and retrieved_context.strip():
            user_message_content = (
                f"=== FILE CONTEXT & DATA ===\n"
                f"{retrieved_context}\n\n"
                f"=== USER QUESTION ===\n"
                f"{question}"
            )
        else:
            user_message_content = question

        messages.append({"role": "user", "content": user_message_content})
        return messages

    async def generate_answer(
        self,
        question: str,
        retrieved_context: str,
        chunks: Optional[List[RetrievedChunk]] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ) -> LLMGenerationResponse:
        """
        Generates a grounded, factual response using OpenAI Chat Completions.

        Args:
            question: The user's input question.
            retrieved_context: Formatted context blocks from RetrievalService.
            chunks: List of RetrievedChunk objects for structured citation assembly.
            conversation_history: Optional list of previous chat turns.
            model: Optional model override.
            temperature: Optional temperature override.

        Returns:
            LLMGenerationResponse containing answer text, citations, and model info.
        """
        if not question or not question.strip():
            raise BadRequestException("User question cannot be empty.")

        # Build structured citations
        citations: List[SourceCitation] = []
        if chunks:
            for c in chunks:
                citations.append(
                    SourceCitation(
                        document_id=c.document_id,
                        chunk_id=c.chunk_id,
                        filename=c.filename,
                        citation_label=c.citation_label,
                        page=c.page,
                        sheet=c.sheet,
                        row=c.row,
                        slide=c.slide,
                        score=c.score,
                    )
                )

        # If OPENAI_API_KEY is not configured, gracefully synthesize from structured calculations and vector context
        if not self.api_key or not self.api_key.strip():
            if "STRUCTURED DATA" in retrieved_context:
                parts = retrieved_context.split("STRUCTURED DATA")
                analysis_blocks = []
                for p in parts[1:]:
                    block = p.split("===\n", 1)[-1].split("=== DOCUMENT CONTEXT ===")[0].strip()
                    if block:
                        analysis_blocks.append(block)
                combined_analysis = "\n\n".join(analysis_blocks) if analysis_blocks else retrieved_context
                answer_text = (
                    f"### 📊 Structured Data Analysis Result\n\n"
                    f"{combined_analysis}\n\n"
                    f"---\n"
                    f"*(Generated via Deterministic Pandas Analysis Layer. Set `OPENAI_API_KEY` in `.env` for GPT-4o conversational synthesis)*"
                )
            elif chunks:
                import re
                top_chunks_text = "\n\n".join([
                    f"> **{re.sub(r'^[a-f0-9\\-]{36}_', '', c.citation_label)}**:\n> {c.text}"
                    for c in chunks[:3]
                ])
                answer_text = (
                    f"### 📄 Relevant Document Excerpts\n\n"
                    f"{top_chunks_text}\n\n"
                    f"---\n"
                    f"*(Retrieved via Qdrant BGE-M3 vector search. Set `OPENAI_API_KEY` in `.env` for GPT-4o conversational synthesis)*"
                )
            else:
                answer_text = (
                    "I could not find relevant information in the uploaded documents to answer this question.\n\n"
                    "*(Set `OPENAI_API_KEY` in `.env` to enable full OpenAI LLM synthesis)*"
                )

            return LLMGenerationResponse(
                answer=answer_text,
                citations=citations,
                model="deterministic-rag-synthesizer",
                total_tokens=0,
            )

        target_model = model or self.model
        if self.base_url and "openrouter.ai" in self.base_url and "/" not in target_model:
            target_model = f"openai/{target_model}"
        target_temp = temperature if temperature is not None else self.temperature
        client = self._get_async_client()

        messages = self._build_prompt_messages(
            question=question.strip(),
            retrieved_context=retrieved_context,
            conversation_history=conversation_history,
        )

        # Fallback sequence in case of 503 high demand or 429 rate limits
        model_candidates = [target_model]
        if self.api_key and self.api_key.startswith("AQ."):
            # Google AI candidates
            for backup in ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.7-flash"]:
                if backup not in model_candidates:
                    model_candidates.append(backup)

        last_error = None
        for current_model in model_candidates:
            try:
                logger.info(f"Generating LLM completion with model '{current_model}' (temp={target_temp})...")
                response = await client.chat.completions.create(
                    model=current_model,
                    messages=messages,  # type: ignore[arg-type]
                    temperature=target_temp,
                    max_tokens=self.max_tokens,
                )

                answer_text = response.choices[0].message.content or ""
                total_tokens = response.usage.total_tokens if response.usage else None

                # Build structured citations
                citations: List[SourceCitation] = []
                if chunks:
                    for c in chunks:
                        citations.append(
                            SourceCitation(
                                document_id=c.document_id,
                                chunk_id=c.chunk_id,
                                filename=c.filename,
                                citation_label=c.citation_label,
                                page=c.page,
                                sheet=c.sheet,
                                row=c.row,
                                slide=c.slide,
                                score=c.score,
                            )
                        )

                return LLMGenerationResponse(
                    answer=answer_text,
                    citations=citations,
                    model=current_model,
                    total_tokens=total_tokens,
                )

            except Exception as exc:
                error_str = str(exc)
                logger.warning(f"Model '{current_model}' failed with: {error_str}. Checking fallback...")
                last_error = exc
                # If it's a 503, 429, or 404, try the next model candidate
                if any(k in error_str for k in ["503", "429", "404", "quota", "demand", "UNAVAILABLE"]):
                    continue
                else:
                    # Non-transient error, re-raise or break
                    break

        logger.error(f"All LLM generation models failed: {last_error}", exc_info=True)
        error_str = str(last_error) if last_error else "Unknown error"
        
        # Graceful fallback: return direct document excerpts if available
        if chunks or (chunks is not None):
            import re
            top_chunks_text = "\n\n".join([
                f"> **{re.sub(r'^[a-f0-9\\-]{36}_', '', c.citation_label)}**:\n> {c.text}"
                for c in (chunks or [])[:3]
            ])
            citations = [
                SourceCitation(
                    document_id=c.document_id,
                    chunk_id=c.chunk_id,
                    filename=c.filename,
                    citation_label=c.citation_label,
                    page=c.page,
                    sheet=c.sheet,
                    row=c.row,
                    slide=c.slide,
                    score=c.score,
                ) for c in (chunks or [])
            ]
            return LLMGenerationResponse(
                answer=(
                    f"### 📄 Relevant Document Excerpts\n\n"
                    f"{top_chunks_text}\n\n"
                    f"---\n"
                    f"> ⚠️ **Notice**: AI service temporarily experienced high demand ({error_str[:120]}). Displaying direct verified excerpts retrieved from your indexed documents."
                ),
                citations=citations,
                model="qdrant-context-fallback",
                total_tokens=0,
            )

        raise AppException(f"LLM Generation failed: {error_str}")

    async def generate_stream(
        self,
        question: str,
        retrieved_context: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        model: Optional[str] = None,
    ) -> AsyncGenerator[str, None]:
        """Streams LLM tokens asynchronously for Server-Sent Events (SSE) chat responses."""
        target_model = model or self.model
        client = self._get_async_client()

        messages = self._build_prompt_messages(
            question=question.strip(),
            retrieved_context=retrieved_context,
            conversation_history=conversation_history,
        )

        try:
            stream = await client.chat.completions.create(
                model=target_model,
                messages=messages,  # type: ignore[arg-type]
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                stream=True,
            )

            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as exc:
            logger.error(f"Error during LLM streaming: {exc}", exc_info=True)
            yield f"\n\n[Error generating response: {str(exc)}]"
