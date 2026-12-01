from typing import Any, Dict, List, Optional
from qdrant_client import AsyncQdrantClient
from app.services.vector_store.collection import CollectionManager
from app.services.vector_store.delete import VectorDeleter
from app.services.vector_store.qdrant_client import (
    close_qdrant_client,
    get_async_qdrant_client,
    get_qdrant_client,
    ping_qdrant,
)
from app.services.vector_store.search import VectorSearchResult, VectorSearcher
from app.services.vector_store.upsert import VectorUpserter


class VectorStoreService:
    """
    Unified Vector Store façade orchestrating collection management,
    vector upsertion, similarity search, and point deletion against Qdrant.
    """

    def __init__(self, client: Optional[AsyncQdrantClient] = None):
        self.client = client or get_async_qdrant_client()
        self.collections = CollectionManager(self.client)
        self.upserter = VectorUpserter(self.client)
        self.searcher = VectorSearcher(self.client)
        self.deleter = VectorDeleter(self.client)

    async def initialize(self, collection_name: Optional[str] = None) -> bool:
        """Ensures the collection and payload indexes exist."""
        return await self.collections.ensure_collection(collection_name)

    async def upsert_chunks(
        self,
        embedded_items: List[Dict[str, Any]],
        collection_name: Optional[str] = None,
    ) -> int:
        """Upserts embedded document chunks into Qdrant."""
        return await self.upserter.upsert_embedded_chunks(
            embedded_items=embedded_items,
            collection_name=collection_name,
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
        """Performs vector similarity search with optional filtering."""
        return await self.searcher.search(
            query_vector=query_vector,
            limit=limit,
            score_threshold=score_threshold,
            document_ids=document_ids,
            file_types=file_types,
            user_id=user_id,
            collection_name=collection_name,
        )

    async def scroll_chunks(
        self,
        limit: int = 24,
        document_ids: Optional[List[str]] = None,
        file_types: Optional[List[str]] = None,
        user_id: Optional[str] = None,
        collection_name: Optional[str] = None,
    ) -> List[VectorSearchResult]:
        """Retrieves chunks in document order for comprehensive document overviews."""
        return await self.searcher.scroll_chunks(
            limit=limit,
            document_ids=document_ids,
            file_types=file_types,
            user_id=user_id,
            collection_name=collection_name,
        )

    async def delete_document_vectors(
        self,
        document_id: str,
        collection_name: Optional[str] = None,
    ) -> None:
        """Deletes all vector points associated with a document."""
        await self.deleter.delete_by_document_id(
            document_id=document_id,
            collection_name=collection_name,
        )


__all__ = [
    "VectorStoreService",
    "CollectionManager",
    "VectorUpserter",
    "VectorSearcher",
    "VectorSearchResult",
    "VectorDeleter",
    "get_async_qdrant_client",
    "get_qdrant_client",
    "ping_qdrant",
    "close_qdrant_client",
]
