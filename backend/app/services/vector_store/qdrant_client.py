import logging
from typing import Any, Dict, Optional
from qdrant_client import AsyncQdrantClient, QdrantClient
from app.config.settings import settings

logger = logging.getLogger("rag_chatbot.vector_store")

_async_client: Optional[AsyncQdrantClient] = None
_sync_client: Optional[QdrantClient] = None


def get_async_qdrant_client() -> AsyncQdrantClient:
    """Provides a singleton AsyncQdrantClient instance."""
    global _async_client
    if _async_client is None:
        logger.info(f"Connecting AsyncQdrantClient to {settings.QDRANT_HOST}:{settings.QDRANT_PORT}...")
        _async_client = AsyncQdrantClient(
            host=settings.QDRANT_HOST,
            port=settings.QDRANT_PORT,
            api_key=settings.QDRANT_API_KEY if settings.QDRANT_API_KEY else None,
            timeout=30.0,
            check_compatibility=False,
        )
    return _async_client


def get_qdrant_client() -> QdrantClient:
    """Provides a singleton synchronous QdrantClient instance."""
    global _sync_client
    if _sync_client is None:
        logger.info(f"Connecting QdrantClient to {settings.QDRANT_HOST}:{settings.QDRANT_PORT}...")
        _sync_client = QdrantClient(
            host=settings.QDRANT_HOST,
            port=settings.QDRANT_PORT,
            api_key=settings.QDRANT_API_KEY if settings.QDRANT_API_KEY else None,
            timeout=30.0,
            check_compatibility=False,
        )
    return _sync_client


async def ping_qdrant() -> Dict[str, Any]:
    """Tests connectivity and returns Qdrant cluster information."""
    try:
        client = get_async_qdrant_client()
        collections = await client.get_collections()
        return {
            "status": "connected",
            "host": settings.QDRANT_HOST,
            "port": settings.QDRANT_PORT,
            "collections_count": len(collections.collections),
            "collections": [c.name for c in collections.collections],
        }
    except Exception as exc:
        logger.error(f"Failed to connect to Qdrant: {exc}", exc_info=True)
        return {
            "status": "disconnected",
            "host": settings.QDRANT_HOST,
            "port": settings.QDRANT_PORT,
            "error": str(exc),
        }


async def close_qdrant_client() -> None:
    """Closes active Qdrant connections."""
    global _async_client, _sync_client
    if _async_client is not None:
        await _async_client.close()
        _async_client = None
    if _sync_client is not None:
        _sync_client.close()
        _sync_client = None
    logger.info("Qdrant client connections closed.")
