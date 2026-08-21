import logging
from typing import Any, Dict, Optional
from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import (
    Distance,
    HnswConfigDiff,
    PayloadSchemaType,
    VectorParams,
)
from app.config.settings import settings
from app.core.exceptions import AppException
from app.services.vector_store.qdrant_client import get_async_qdrant_client

logger = logging.getLogger("rag_chatbot.vector_store.collection")


class CollectionManager:
    """Handles Qdrant collection lifecycle, HNSW indexing, and payload schemas."""

    def __init__(self, client: Optional[AsyncQdrantClient] = None):
        self.client = client or get_async_qdrant_client()

    async def ensure_collection(
        self,
        collection_name: Optional[str] = None,
        vector_size: int = settings.EMBEDDING_DIMENSION,
        distance: Distance = Distance.COSINE,
    ) -> bool:
        """
        Idempotently creates a Qdrant vector collection with HNSW indexing
        and payload indexes if it does not already exist.

        Returns:
            bool: True if created, False if already existed.
        """
        name = collection_name or settings.QDRANT_COLLECTION

        try:
            collections_res = await self.client.get_collections()
            existing_names = [c.name for c in collections_res.collections]

            if name in existing_names:
                logger.debug(f"Collection '{name}' already exists.")
                return False

            logger.info(f"Creating Qdrant collection '{name}' (dimension={vector_size}, distance={distance.value})...")
            await self.client.create_collection(
                collection_name=name,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=distance,
                ),
                hnsw_config=HnswConfigDiff(
                    m=16,
                    ef_construct=128,
                    full_scan_threshold=10000,
                ),
            )

            # Create high-speed payload filters
            await self._create_payload_indexes(name)
            logger.info(f"Successfully created collection '{name}' with payload indexes.")
            return True

        except Exception as exc:
            logger.error(f"Error creating collection '{name}': {exc}", exc_info=True)
            raise AppException(f"Failed to ensure Qdrant collection '{name}': {str(exc)}")

    async def _create_payload_indexes(self, collection_name: str) -> None:
        """Creates keyword and integer payload indexes for filtered nearest-neighbor search."""
        payload_indexes = [
            ("user_id", PayloadSchemaType.KEYWORD),
            ("document_id", PayloadSchemaType.KEYWORD),
            ("file_type", PayloadSchemaType.KEYWORD),
            ("filename", PayloadSchemaType.KEYWORD),
            ("page", PayloadSchemaType.INTEGER),
            ("sheet", PayloadSchemaType.KEYWORD),
            ("row", PayloadSchemaType.INTEGER),
            ("slide", PayloadSchemaType.INTEGER),
        ]

        for field_name, field_type in payload_indexes:
            try:
                await self.client.create_payload_index(
                    collection_name=collection_name,
                    field_name=field_name,
                    field_schema=field_type,
                )
            except Exception as e:
                logger.warning(f"Could not create index for '{field_name}' on '{collection_name}': {e}")

    async def get_collection_info(self, collection_name: Optional[str] = None) -> Dict[str, Any]:
        """Retrieves collection statistics, vectors count, and status."""
        name = collection_name or settings.QDRANT_COLLECTION
        try:
            info = await self.client.get_collection(collection_name=name)
            return {
                "collection_name": name,
                "status": info.status.value,
                "vectors_count": info.points_count or 0,
                "indexed_vectors_count": info.indexed_vectors_count or 0,
                "segments_count": info.segments_count,
            }
        except Exception as exc:
            logger.error(f"Error fetching info for collection '{name}': {exc}", exc_info=True)
            raise AppException(f"Failed to get collection info for '{name}': {str(exc)}")

    async def delete_collection(self, collection_name: str) -> bool:
        """Drops a collection completely."""
        try:
            await self.client.delete_collection(collection_name=collection_name)
            logger.info(f"Deleted collection '{collection_name}'.")
            return True
        except Exception as exc:
            logger.error(f"Error deleting collection '{collection_name}': {exc}", exc_info=True)
            raise AppException(f"Failed to delete collection '{collection_name}': {str(exc)}")
