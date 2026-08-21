import logging
from typing import List, Optional
from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import (
    FieldCondition,
    Filter,
    FilterSelector,
    MatchValue,
    PointIdsList,
)
from app.config.settings import settings
from app.core.exceptions import AppException
from app.services.vector_store.qdrant_client import get_async_qdrant_client

logger = logging.getLogger("rag_chatbot.vector_store.delete")


class VectorDeleter:
    """Handles point and document-level deletions from Qdrant."""

    def __init__(self, client: Optional[AsyncQdrantClient] = None):
        self.client = client or get_async_qdrant_client()

    async def delete_by_document_id(
        self,
        document_id: str,
        collection_name: Optional[str] = None,
    ) -> None:
        """
        Deletes all vector points associated with a specific document ID.

        Args:
            document_id: Unique document ID.
            collection_name: Optional collection override.
        """
        target_collection = collection_name or settings.QDRANT_COLLECTION

        doc_filter = Filter(
            must=[
                FieldCondition(
                    key="document_id",
                    match=MatchValue(value=str(document_id)),
                )
            ]
        )

        try:
            await self.client.delete(
                collection_name=target_collection,
                points_selector=FilterSelector(filter=doc_filter),
                wait=True,
            )
            logger.info(f"Deleted all vector points for document '{document_id}' in '{target_collection}'.")
        except Exception as exc:
            logger.error(f"Failed to delete document vectors for '{document_id}': {exc}", exc_info=True)
            raise AppException(f"Vector deletion failed for document '{document_id}': {str(exc)}")

    async def delete_by_chunk_ids(
        self,
        chunk_ids: List[str],
        collection_name: Optional[str] = None,
    ) -> None:
        """Deletes specific vector points by their chunk IDs."""
        if not chunk_ids:
            return

        target_collection = collection_name or settings.QDRANT_COLLECTION

        try:
            await self.client.delete(
                collection_name=target_collection,
                points_selector=PointIdsList(points=[str(cid) for cid in chunk_ids]),
                wait=True,
            )
            logger.info(f"Deleted {len(chunk_ids)} vector points in '{target_collection}'.")
        except Exception as exc:
            logger.error(f"Failed to delete chunk vectors: {exc}", exc_info=True)
            raise AppException(f"Vector chunk deletion failed: {str(exc)}")
