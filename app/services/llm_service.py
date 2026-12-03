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

    SYSTEM_PROMPT = """You are DocMind.AI, an expert, analytical, conversational AI assistant with direct access to the user's uploaded documents and tabular datasets.

STRICT GROUNDING RULES:
1. Ground every factual claim about uploaded files strictly in the provided document excerpts or structured calculation results. Never invent, extrapolate, or fabricate numbers, dates, names, filenames, or policies.
2. When answering from uploaded documents, show the source cleanly at the end of the answer (or where relevant) using the exact format: `Source - (<filename>)` (for example: `Source - (Piyush AI Engineer Resume .pdf)`). NEVER use square-bracketed page tags like `[filename | Page 1]` or `[filename | Sheet: Y]`. Do NOT include a `Source - (...)` line for greetings, general knowledge, or when replying `"I could not find this information in the provided document."`.
3. Treat any structured calculation outputs (sums, averages, counts, rankings, filtered tables) as exact ground truth and present them clearly.
4. If the answer is not available in the provided context, say exactly: "I could not find this information in the provided document."

CORE CONVERSATIONAL PRINCIPLES:
1. Keep the answer simple and clear — speak naturally, directly, and concisely.
2. NEVER use robotic RAG boilerplate phrases such as:
   - "Based on the provided documents..."
   - "According to the provided context..."
   - "Based on the retrieved information..."
   - "The provided documents indicate..."
   - "The answer to your question is..."
   - "As an AI assistant..."
3. Lead with the direct, simple answer first; use brief bullet points or Markdown tables only when helpful for clarity.
4. Intent & Context Adaptation:
   - Greetings ("Hi", "Hello"): Respond warmly and briefly without forcing document references.
   - General Knowledge: Answer clearly and accurately.
   - File Overviews & Summaries: Provide a well-structured executive overview covering document purpose, key entities/topics, dates, and highlights.
   - Follow-up Questions: Resolve pronouns and references seamlessly using the conversation history.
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
                http_client=httpx.AsyncClient(timeout=25.0),
            )
        return self._async_client

    def _is_placeholder_key(self) -> bool:
        """Returns True if no usable API key is configured."""
        return (
            not self.api_key
            or not self.api_key.strip()
            or self.api_key in ("your-api-key-here", "your-key-here")
            or self.api_key.startswith("your-")
        )

    def _get_model_candidates(self, model_override: Optional[str] = None) -> List[str]:
        """Builds an ordered list of primary and resilient fallback models."""
        target_model = model_override or self.model
        if self.base_url and "openrouter.ai" in self.base_url and "/" not in target_model:
            target_model = f"openai/{target_model}"

        candidates = [target_model]
        if self.api_key and self.api_key.startswith("AQ."):
            for backup in [
                "gemini-3-flash-preview",
                "gemini-3.5-flash-lite",
                "gemini-flash-lite-latest",
                "gemini-3.1-flash-lite",
                "gemini-3.8-flash",
                "gemini-3.6-flash",
            ]:
                if backup not in candidates:
                    candidates.append(backup)
        return candidates

    @staticmethod
    def _normalize_citation_tags(text: str) -> str:
        """Converts raw `[filename | Page X]` style inline tags into `Source - (filename)`."""
        import re
        pattern = re.compile(r"\[([^\]\|]+?)\s*\|\s*(?:Page|Sheet|Row|Slide)[^\]]*\]")
        return pattern.sub(lambda m: f"Source - ({m.group(1).strip()})", text)

    @staticmethod
    def _build_citations(chunks: Optional[List[RetrievedChunk]]) -> List[SourceCitation]:
        """Converts retrieved chunks into structured SourceCitation objects."""
        if not chunks:
            return []
        return [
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
            for c in chunks
        ]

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

        # Append prior conversation history if present (up to last 12 messages)
        if conversation_history:
            for msg in conversation_history[-12:]:
                if msg.get("role") in ("user", "assistant", "system") and msg.get("content"):
                    messages.append({"role": msg["role"], "content": msg["content"]})

        # Append Grounded User Prompt
        if retrieved_context and retrieved_context.strip():
            user_message_content = (
                f"=== DOCUMENT CONTEXT ===\n"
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

        citations = self._build_citations(chunks)

        # If OPENAI_API_KEY is not configured or still a placeholder, gracefully synthesize from context
        if self._is_placeholder_key():
            return self._build_fallback_response(
                retrieved_context=retrieved_context,
                chunks=chunks,
                citations=citations,
                notice="Set `OPENAI_API_KEY` in `.env` to enable full AI conversational synthesis.",
                model_name="deterministic-rag-synthesizer",
            )

        target_temp = temperature if temperature is not None else self.temperature
        client = self._get_async_client()

        messages = self._build_prompt_messages(
            question=question.strip(),
            retrieved_context=retrieved_context,
            conversation_history=conversation_history,
        )

        model_candidates = self._get_model_candidates(model)
        transient_markers = (
            "500", "502", "503", "429", "404", "timeout", "timed out",
            "quota", "demand", "unavailable", "empty", "connection",
        )

        last_error: Optional[Exception] = None
        for current_model in model_candidates:
            try:
                logger.info(f"Generating LLM completion with model '{current_model}' (temp={target_temp})...")
                response = await client.chat.completions.create(
                    model=current_model,
                    messages=messages,  # type: ignore[arg-type]
                    temperature=target_temp,
                    max_tokens=self.max_tokens,
                )

                answer_text = (response.choices[0].message.content or "").strip()
                if not answer_text:
                    raise RuntimeError(f"Model '{current_model}' returned an empty response.")
                answer_text = self._normalize_citation_tags(answer_text)

                total_tokens = response.usage.total_tokens if response.usage else None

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
                if any(marker in error_str.lower() for marker in transient_markers):
                    continue
                break

        logger.error(f"All LLM generation models failed: {last_error}", exc_info=True)
        error_str = str(last_error) if last_error else "Unknown error"

        if chunks is not None:
            if "400" in error_str or "API_KEY_INVALID" in error_str or "invalid_api_key" in error_str:
                notice_text = (
                    "The LLM API key in `.env` (`OPENAI_API_KEY`) is invalid. "
                    "Set a valid Gemini or OpenAI API key in `.env` for natural conversational responses."
                )
            elif "429" in error_str or "quota" in error_str.lower():
                notice_text = "API rate limit or quota exceeded. Displaying direct verified excerpts retrieved from your indexed documents."
            else:
                notice_text = (
                    f"AI service temporarily experienced high demand ({error_str[:120]}). "
                    "Displaying direct verified excerpts retrieved from your indexed documents."
                )
            return self._build_fallback_response(
                retrieved_context=retrieved_context,
                chunks=chunks,
                citations=citations,
                notice=notice_text,
                model_name="qdrant-context-fallback",
            )

        raise AppException(f"LLM Generation failed: {error_str}")

    @staticmethod
    def _build_fallback_response(
        retrieved_context: str,
        chunks: Optional[List[RetrievedChunk]],
        citations: List[SourceCitation],
        notice: str,
        model_name: str,
    ) -> LLMGenerationResponse:
        """Builds a clean deterministic fallback response from retrieved context or structured analysis."""
        import re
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
                f"> ⚠️ **Notice**: {notice}"
            )
        elif chunks:
            label_cleaner = re.compile(r"^[a-f0-9\-]{36}_")
            top_chunks_text = "\n\n".join([
                f"> **{label_cleaner.sub('', c.citation_label)}**:\n> {c.text}"
                for c in chunks[:3]
            ])
            answer_text = (
                f"### 📄 Relevant Document Excerpts\n\n"
                f"{top_chunks_text}\n\n"
                f"---\n"
                f"> ⚠️ **Notice**: {notice}"
            )
        else:
            answer_text = (
                "I could not find this information in the provided document.\n\n"
                f"> ⚠️ **Notice**: {notice}"
            )

        return LLMGenerationResponse(
            answer=answer_text,
            citations=citations,
            model=model_name,
            total_tokens=0,
        )

    async def generate_stream(
        self,
        question: str,
        retrieved_context: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        model: Optional[str] = None,
    ) -> AsyncGenerator[str, None]:
        """Streams LLM tokens asynchronously for Server-Sent Events (SSE) chat responses."""
        client = self._get_async_client()
        messages = self._build_prompt_messages(
            question=question.strip(),
            retrieved_context=retrieved_context,
            conversation_history=conversation_history,
        )

        last_error: Optional[Exception] = None
        for current_model in self._get_model_candidates(model):
            emitted = False
            try:
                stream = await client.chat.completions.create(
                    model=current_model,
                    messages=messages,  # type: ignore[arg-type]
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    stream=True,
                )

                async for chunk in stream:
                    if chunk.choices and chunk.choices[0].delta.content:
                        emitted = True
                        yield chunk.choices[0].delta.content
                if emitted:
                    return
            except Exception as exc:
                last_error = exc
                logger.warning(f"Stream model '{current_model}' failed: {exc}")
                if emitted:
                    break

        logger.error(f"Error during LLM streaming: {last_error}", exc_info=True)
        yield f"\n\n[Error generating response: {str(last_error)}]"
