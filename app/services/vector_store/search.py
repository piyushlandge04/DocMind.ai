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

        Args:
            query_vector: 1024-dimensional query vector.
            limit: Top-K matches to retrieve.
            score_threshold: Optional minimum cosine similarity cut-off.
            document_ids: Optional filter to restrict search to specific documents.
            file_types: Optional filter to restrict search to specific file formats.
            user_id: Optional filter to restrict search to documents owned by authenticated user.
            collection_name: Optional collection override.

        Returns:
            List[VectorSearchResult]: Ordered matches with scores and payload metadata.
        """
        target_collection = collection_name or settings.QDRANT_COLLECTION

        # Build payload filters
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

        qdrant_filter = Filter(must=filter_conditions) if filter_conditions else None

        try:
            # Query vector points
            scored_points: List[ScoredPoint] = await self.client.query_points(
                collection_name=target_collection,
                query=query_vector,
                limit=limit,
                score_threshold=score_threshold,
                query_filter=qdrant_filter,
                with_payload=True,
            )
            # Handle response points
            points = scored_points.points if hasattr(scored_points, "points") else scored_points

            results: List[VectorSearchResult] = []
            for point in points:
                payload = point.payload or {}
                results.append(
                    VectorSearchResult(
                        chunk_id=str(payload.get("chunk_id") or point.id),
                        document_id=str(payload.get("document_id") or ""),
                        score=float(point.score),
                        text=str(payload.get("text") or ""),
                        filename=str(payload.get("filename") or ""),
                        file_type=str(payload.get("file_type") or ""),
                        page=payload.get("page"),
                        sheet=payload.get("sheet"),
                        row=payload.get("row"),
                        slide=payload.get("slide"),
                        metadata=payload,
                    )
                )

            return results

        except Exception as exc:
            logger.error(f"Vector search failed on '{target_collection}': {exc}", exc_info=True)
            raise AppException(f"Vector search failed: {str(exc)}")
