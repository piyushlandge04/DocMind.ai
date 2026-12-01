import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field
from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import (
    FieldCondition,
    Filter,
    MatchAny,
    MatchValue,
    ScoredPoint,
)
from app.config.settings import settings
from app.core.exceptions import AppException
from app.services.vector_store.qdrant_client import get_async_qdrant_client

logger = logging.getLogger("rag_chatbot.vector_store.search")


class VectorSearchResult(BaseModel):
    """Normalized vector search match result."""

    chunk_id: str
    document_id: str
    score: float = Field(description="Cosine similarity score (0.0 to 1.0)")
    text: str = Field(description="Extracted chunk text for prompt context")
    filename: str
    file_type: str
    page: Optional[int] = None
    sheet: Optional[str] = None
    row: Optional[int] = None
    slide: Optional[int] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(from_attributes=True)


class VectorSearcher:
    """Handles semantic similarity search and filtered retrieval in Qdrant."""

    def __init__(self, client: Optional[AsyncQdrantClient] = None):
        self.client = client or get_async_qdrant_client()

    @staticmethod
    def _build_filter(
        document_ids: Optional[List[str]] = None,
        file_types: Optional[List[str]] = None,
        user_id: Optional[str] = None,
    ) -> Optional[Filter]:
        """Builds Qdrant payload filter for tenant, document, and file-type scoping."""
        filter_conditions = []
        if user_id:
            filter_conditions.append(
                FieldCondition(key="user_id", match=MatchValue(value=str(user_id)))
            )

        if document_ids:
            if len(document_ids) == 1:
                filter_conditions.append(
                    FieldCondition(key="document_id", match=MatchValue(value=document_ids[0]))
                )
            else:
                filter_conditions.append(
                    FieldCondition(key="document_id", match=MatchAny(any=document_ids))
                )

        if file_types:
            if len(file_types) == 1:
                filter_conditions.append(
                    FieldCondition(key="file_type", match=MatchValue(value=file_types[0]))
                )
            else:
                filter_conditions.append(
                    FieldCondition(key="file_type", match=MatchAny(any=file_types))
                )

        return Filter(must=filter_conditions) if filter_conditions else None

    @staticmethod
    def _to_search_result(point: Any, default_score: float = 1.0) -> VectorSearchResult:
        """Converts a Qdrant ScoredPoint or Record into a VectorSearchResult."""
        payload = point.payload or {}
        score = float(point.score) if hasattr(point, "score") and point.score is not None else default_score
        return VectorSearchResult(
            chunk_id=str(payload.get("chunk_id") or point.id),
            document_id=str(payload.get("document_id") or ""),
            score=score,
            text=str(payload.get("text") or ""),
            filename=str(payload.get("filename") or ""),
            file_type=str(payload.get("file_type") or ""),
            page=payload.get("page"),
            sheet=payload.get("sheet"),
            row=payload.get("row"),
            slide=payload.get("slide"),
            metadata=payload,
        )

    async def search(
        self,
        query_vector: List[float],
        limit: int = 10,
        score_threshold: Optional[float] = None,
        document_ids: Optional[List[str]] = None,
        file_types: Optional[List[str]] = None,
        user_id: Optional[str] = None,
        collection_name: Optional[str] = None,
    ) -> List[VectorSearchResult]:
        """
        Executes an Approximate Nearest Neighbor (ANN) search in Qdrant with optional filters.
        """
        target_collection = collection_name or settings.QDRANT_COLLECTION
        qdrant_filter = self._build_filter(
            document_ids=document_ids,
            file_types=file_types,
            user_id=user_id,
        )

        try:
            scored_points: List[ScoredPoint] = await self.client.query_points(
                collection_name=target_collection,
                query=query_vector,
                limit=limit,
                score_threshold=score_threshold,
                query_filter=qdrant_filter,
                with_payload=True,
            )
            points = scored_points.points if hasattr(scored_points, "points") else scored_points
            return [self._to_search_result(point) for point in points]

        except Exception as exc:
            logger.error(f"Vector search failed on '{target_collection}': {exc}", exc_info=True)
            raise AppException(f"Vector search failed: {str(exc)}")

    async def scroll_chunks(
        self,
        limit: int = 24,
        document_ids: Optional[List[str]] = None,
        file_types: Optional[List[str]] = None,
        user_id: Optional[str] = None,
        collection_name: Optional[str] = None,
    ) -> List[VectorSearchResult]:
        """
        Retrieves chunks directly in document order for full-document overviews and summaries.
        """
        target_collection = collection_name or settings.QDRANT_COLLECTION
        qdrant_filter = self._build_filter(
            document_ids=document_ids,
            file_types=file_types,
            user_id=user_id,
        )

        try:
            records, _ = await self.client.scroll(
                collection_name=target_collection,
                scroll_filter=qdrant_filter,
                limit=limit,
                with_payload=True,
                with_vectors=False,
            )
            results = [self._to_search_result(rec, default_score=1.0) for rec in records]
            results.sort(
                key=lambda r: (
                    r.filename,
                    r.page if r.page is not None else 0,
                    r.slide if r.slide is not None else 0,
                    r.row if r.row is not None else 0,
                    int(r.metadata.get("chunk_index", 0)) if str(r.metadata.get("chunk_index", "")).isdigit() else 0,
                )
            )
            return results
        except Exception as exc:
            logger.warning(f"Vector scroll failed on '{target_collection}': {exc}")
            return []
