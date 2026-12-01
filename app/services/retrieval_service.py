import logging
import re
from typing import Any, Dict, List, Optional, Set, Union
import uuid
from pydantic import BaseModel, ConfigDict, Field
from app.config.settings import settings
from app.core.exceptions import BadRequestException
from app.services.base import BaseService
from app.services.embedding_service import EmbeddingService
from app.services.vector_store import VectorSearchResult, VectorStoreService

logger = logging.getLogger("rag_chatbot.retrieval")

_STOPWORDS: Set[str] = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could", "should",
    "this", "that", "these", "those", "it", "its", "what", "which", "who", "whom",
    "where", "when", "why", "how", "about", "into", "through", "during", "me", "my",
    "tell", "give", "show", "find", "please", "can", "you", "explain", "describe",
}


class RetrievedChunk(BaseModel):
    """Normalized retrieved chunk container with score and citation metadata."""

    chunk_id: str
    document_id: str
    score: float = Field(description="Cosine similarity score (0.0 to 1.0)")
    text: str = Field(description="Content text of chunk")
    filename: str
    file_type: str
    page: Optional[int] = None
    sheet: Optional[str] = None
    row: Optional[int] = None
    slide: Optional[int] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    citation_label: str = Field(description="Human-readable citation anchor")

    model_config = ConfigDict(from_attributes=True)


class RetrievalResult(BaseModel):
    """Complete structured output from the RAG retrieval pipeline."""

    query: str
    chunks: List[RetrievedChunk]
    context_text: str = Field(description="Formatted and grounded context text ready for LLM prompt injection")
    total_retrieved: int

    model_config = ConfigDict(from_attributes=True)


class RetrievalService(BaseService):
    """
    RAG Retrieval Service orchestrating:
    Query -> BGE-M3 Dense Embedding -> Qdrant Vector Search -> Score Filtering -> Context Assembly.
    """

    def __init__(
        self,
        embedding_service: Optional[EmbeddingService] = None,
        vector_store: Optional[VectorStoreService] = None,
        default_top_k: int = settings.DEFAULT_TOP_K,
        default_threshold: float = settings.DEFAULT_SIMILARITY_THRESHOLD,
    ):
        self.embedding_service = embedding_service or EmbeddingService.get_instance()
        self.vector_store = vector_store or VectorStoreService()
        self.default_top_k = default_top_k
        self.default_threshold = default_threshold

    async def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        similarity_threshold: Optional[float] = None,
        document_ids: Optional[List[Union[str, uuid.UUID]]] = None,
        file_types: Optional[List[str]] = None,
        user_id: Optional[Union[str, uuid.UUID]] = None,
        collection_name: Optional[str] = None,
    ) -> RetrievalResult:
        """
        Executes semantic retrieval for a user question.

        Args:
            query: User question string.
            top_k: Max chunks to retrieve (defaults to settings.DEFAULT_TOP_K).
            similarity_threshold: Minimum cosine similarity threshold (defaults to settings.DEFAULT_SIMILARITY_THRESHOLD).
            document_ids: Optional list of document UUIDs to filter search space.
            file_types: Optional list of file extensions (e.g. ['pdf', 'xlsx']) to filter search.
            user_id: Optional user UUID to restrict retrieval to vectors owned by authenticated user.
            collection_name: Optional target Qdrant collection override.

        Returns:
            RetrievalResult containing ranked chunks and assembled context prompt string.
        """
        if not query or not query.strip():
            raise BadRequestException("Search query cannot be empty.")

        clean_query = query.strip()
        k = top_k if top_k is not None else self.default_top_k
        threshold = similarity_threshold if similarity_threshold is not None else self.default_threshold
        candidate_limit = max(k * 2, 12)

        # Format document ID filters as strings
        doc_id_strs: Optional[List[str]] = None
        if document_ids:
            doc_id_strs = [str(did) for did in document_ids]

        user_id_str = str(user_id) if user_id else None

        logger.info(
            f"Retrieving top {k} chunks (candidates={candidate_limit}) for query: '{clean_query[:60]}...' "
            f"(threshold={threshold}, user_id={user_id_str})"
        )

        # 1. Generate Query Vector via BGE-M3
        query_vector = await self.embedding_service.embed_query_async(clean_query)

        # 2. Perform Similarity Search in Qdrant
        search_hits: List[VectorSearchResult] = await self.vector_store.search(
            query_vector=query_vector,
            limit=candidate_limit,
            score_threshold=threshold,
            document_ids=doc_id_strs,
            file_types=file_types,
            user_id=user_id_str,
            collection_name=collection_name,
        )

        # Adaptive fallback for broad summaries or specific document filters
        if not search_hits:
            logger.info("No chunks matched primary threshold; running adaptive fallback search...")
            search_hits = await self.vector_store.search(
                query_vector=query_vector,
                limit=candidate_limit,
                score_threshold=0.0,
                document_ids=doc_id_strs,
                file_types=file_types,
                user_id=user_id_str,
                collection_name=collection_name,
            )

        # 3. Hybrid Keyword/Entity Reranking & Deduplication
        reranked_hits = self._rerank_and_deduplicate(clean_query, search_hits, limit=k)
        retrieved_chunks = self._to_retrieved_chunks(reranked_hits)

        # 4. Construct Grounded Context Text for LLM Prompt
        context_text = self._build_context_text(retrieved_chunks)

        logger.info(f"Retrieved {len(retrieved_chunks)} relevant chunks exceeding similarity threshold {threshold}.")

        return RetrievalResult(
            query=clean_query,
            chunks=retrieved_chunks,
            context_text=context_text,
            total_retrieved=len(retrieved_chunks),
        )

    async def retrieve_overview(
        self,
        query: str = "Document overview and summary",
        limit: int = 16,
        document_ids: Optional[List[Union[str, uuid.UUID]]] = None,
        file_types: Optional[List[str]] = None,
        user_id: Optional[Union[str, uuid.UUID]] = None,
        collection_name: Optional[str] = None,
    ) -> RetrievalResult:
        """
        Retrieves ordered chunks across documents for comprehensive summaries and overviews.
        """
        doc_id_strs = [str(did) for did in document_ids] if document_ids else None
        user_id_str = str(user_id) if user_id else None

        hits: List[VectorSearchResult] = []
        if hasattr(self.vector_store, "scroll_chunks"):
            hits = await self.vector_store.scroll_chunks(
                limit=limit,
                document_ids=doc_id_strs,
                file_types=file_types,
                user_id=user_id_str,
                collection_name=collection_name,
            )

        if not hits:
            return await self.retrieve(
                query=query,
                top_k=min(limit, 8),
                similarity_threshold=0.0,
                document_ids=document_ids,
                file_types=file_types,
                user_id=user_id,
                collection_name=collection_name,
            )

        retrieved_chunks = self._to_retrieved_chunks(hits[:limit])
        context_text = self._build_context_text(retrieved_chunks)
        return RetrievalResult(
            query=query,
            chunks=retrieved_chunks,
            context_text=context_text,
            total_retrieved=len(retrieved_chunks),
        )

    @staticmethod
    def _extract_keywords(query: str) -> List[str]:
        """Extracts meaningful non-stopword tokens for hybrid lexical reranking."""
        tokens = re.findall(r"[a-zA-Z0-9_.-]{2,}", query.lower())
        return [t for t in tokens if t not in _STOPWORDS]

    @classmethod
    def _rerank_and_deduplicate(
        cls,
        query: str,
        hits: List[VectorSearchResult],
        limit: int,
    ) -> List[VectorSearchResult]:
        """
        Combines dense cosine similarity with exact lexical/entity overlap boost
        and removes duplicate chunk text while preserving top-K diversity.
        """
        if not hits:
            return []

        keywords = cls._extract_keywords(query)
        scored: List[tuple[float, VectorSearchResult]] = []
        seen_texts: Set[str] = set()

        for hit in hits:
            normalized_text = " ".join(hit.text.lower().split())
            if not normalized_text or normalized_text in seen_texts:
                continue
            seen_texts.add(normalized_text)

            boost = 0.0
            if keywords:
                searchable = f"{hit.filename.lower()} {normalized_text}"
                matched = sum(1 for kw in keywords if kw in searchable)
                overlap_ratio = matched / len(keywords)
                boost = 0.12 * overlap_ratio

            combined_score = min(1.0, float(hit.score) + boost)
            scored.append((combined_score, hit))

        scored.sort(key=lambda item: item[0], reverse=True)
        reranked: List[VectorSearchResult] = []
        for combined_score, hit in scored[:limit]:
            hit.score = round(combined_score, 4)
            reranked.append(hit)
        return reranked

    def _to_retrieved_chunks(self, hits: List[VectorSearchResult]) -> List[RetrievedChunk]:
        """Transforms raw VectorSearchResult objects into RetrievedChunk models."""
        retrieved_chunks: List[RetrievedChunk] = []
        for hit in hits:
            clean_filename = re.sub(r'^[a-f0-9\-]{36}_', '', hit.filename)
            hit.filename = clean_filename
            citation = self._build_citation_label(hit)
            retrieved_chunks.append(
                RetrievedChunk(
                    chunk_id=hit.chunk_id,
                    document_id=hit.document_id,
                    score=hit.score,
                    text=hit.text,
                    filename=clean_filename,
                    file_type=hit.file_type,
                    page=hit.page,
                    sheet=hit.sheet,
                    row=hit.row,
                    slide=hit.slide,
                    metadata=hit.metadata,
                    citation_label=citation,
                )
            )
        return retrieved_chunks

    def _build_citation_label(self, hit: VectorSearchResult) -> str:
        """Generates clear, deterministic source citation reference."""
        clean_filename = re.sub(r'^[a-f0-9\-]{36}_', '', hit.filename)
        parts = [clean_filename]
        if hit.page is not None:
            parts.append(f"Page {hit.page}")
        if hit.sheet:
            parts.append(f"Sheet: {hit.sheet}")
        if hit.row is not None:
            parts.append(f"Row {hit.row}")
        if hit.slide is not None:
            parts.append(f"Slide {hit.slide}")

        return " | ".join(parts)

    def _build_context_text(self, chunks: List[RetrievedChunk]) -> str:
        """
        Formats retrieved chunks into clear, demarcated context blocks
        for zero-hallucination prompt injection.
        """
        if not chunks:
            return "No relevant context found in uploaded documents."

        blocks = []
        for i, c in enumerate(chunks, 1):
            block = (
                f"--- [SOURCE {i}: {c.citation_label}] (Score: {c.score:.2f}) ---\n"
                f"{c.text.strip()}\n"
            )
            blocks.append(block)

        return "\n".join(blocks)
