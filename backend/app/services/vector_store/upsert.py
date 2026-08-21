import logging
from typing import Any, Dict, List, Optional
import uuid
from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import PointStruct
from app.config.settings import settings
from app.core.exceptions import AppException
from app.services.vector_store.collection import CollectionManager
from app.services.vector_store.qdrant_client import get_async_qdrant_client

logger = logging.getLogger("rag_chatbot.vector_store.upsert")


class VectorUpserter:
    """Handles formatted batch upsertion of document chunk embeddings into Qdrant."""

    def __init__(self, client: Optional[AsyncQdrantClient] = None):
        self.client = client or get_async_qdrant_client()
        self.collection_manager = CollectionManager(self.client)

    async def upsert_embedded_chunks(
        self,
        embedded_items: List[Dict[str, Any]],
        collection_name: Optional[str] = None,
        batch_size: int = 100,
    ) -> int:
        """
        Upserts embedded chunks into Qdrant with standardized metadata payloads.

        Expected Item Format:
        {
            "chunk_id": "...",
            "document_id": "...",
            "vector": [float, ...],
            "text": "...",
            "metadata": {
                "filename": "...",
                "file_type": "...",
                "page": 1,
                "sheet": "Sales",
                "row": 4,
                "slide": 2
            }
        }

        Returns:
            int: Number of points successfully upserted.
        """
        if not embedded_items:
            return 0

        target_collection = collection_name or settings.QDRANT_COLLECTION
        await self.collection_manager.ensure_collection(target_collection)

        points: List[PointStruct] = []
        for item in embedded_items:
            chunk_id_str = str(item.get("chunk_id") or uuid.uuid4())
            document_id_str = str(item.get("document_id") or "")
            vector = item["vector"]
            text_content = item.get("text", "")
            meta = item.get("metadata", {})

            user_id_str = str(item.get("user_id") or meta.get("user_id") or "")

            # Standardized payload structure
            payload: Dict[str, Any] = {
                "user_id": user_id_str,
                "document_id": document_id_str,
                "chunk_id": chunk_id_str,
                "filename": meta.get("filename", ""),
                "file_type": meta.get("file_type", ""),
                "text": text_content,
                "page": meta.get("page"),
                "sheet": meta.get("sheet"),
                "row": meta.get("row"),
                "slide": meta.get("slide"),
            }

            # Include any other non-standard metadata keys
            for k, v in meta.items():
                if k not in payload:
                    payload[k] = v

            points.append(
                PointStruct(
                    id=chunk_id_str,
                    vector=vector,
                    payload=payload,
                )
            )

        try:
            # Upload in batches
            total_points = len(points)
            for i in range(0, total_points, batch_size):
                batch = points[i : i + batch_size]
                await self.client.upsert(
                    collection_name=target_collection,
                    points=batch,
                    wait=True,
                )
            logger.info(f"Successfully upserted {total_points} vectors into '{target_collection}'.")
            return total_points

        except Exception as exc:
            logger.error(f"Error upserting vectors into '{target_collection}': {exc}", exc_info=True)
            raise AppException(f"Vector upsert failed: {str(exc)}")
