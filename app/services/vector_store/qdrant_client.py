import logging
import os
import socket
from typing import Any, Dict, Optional
from qdrant_client import AsyncQdrantClient, QdrantClient
from app.config.settings import settings

logger = logging.getLogger("rag_chatbot.vector_store")

_async_client: Optional[AsyncQdrantClient] = None
_sync_client: Optional[QdrantClient] = None


def is_qdrant_server_online(host: str, port: int, timeout: float = 0.3) -> bool:
    """Quick socket probe to check if Qdrant server is accepting connections."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, int(port)))
        sock.close()
        return result == 0
    except Exception:
        return False


def _create_qdrant_client(client_cls: Any) -> Any:
    """Builds either AsyncQdrantClient or QdrantClient with Qdrant Cloud URL, host, or local disk fallback."""
    api_key = settings.QDRANT_API_KEY if settings.QDRANT_API_KEY else None
    if settings.QDRANT_URL and settings.QDRANT_URL.strip():
        logger.info(f"Connecting {client_cls.__name__} to Qdrant URL {settings.QDRANT_URL}...")
        return client_cls(
            url=settings.QDRANT_URL.strip(),
            api_key=api_key,
            timeout=30.0,
            check_compatibility=False,
        )
    if is_qdrant_server_online(settings.QDRANT_HOST, settings.QDRANT_PORT):
        logger.info(f"Connecting {client_cls.__name__} to {settings.QDRANT_HOST}:{settings.QDRANT_PORT}...")
        return client_cls(
            host=settings.QDRANT_HOST,
            port=settings.QDRANT_PORT,
            api_key=api_key,
            timeout=30.0,
            check_compatibility=False,
        )
    qdrant_dir = os.path.join(os.getcwd(), "data", "qdrant_db")
    os.makedirs(qdrant_dir, exist_ok=True)
    logger.info(
        f"Qdrant server not running at {settings.QDRANT_HOST}:{settings.QDRANT_PORT}. "
        f"Using local persistent Qdrant at '{qdrant_dir}'."
    )
    return client_cls(path=qdrant_dir)


def get_async_qdrant_client() -> AsyncQdrantClient:
    """Provides a singleton AsyncQdrantClient with automatic local disk fallback."""
    global _async_client
    if _async_client is None:
        _async_client = _create_qdrant_client(AsyncQdrantClient)
    return _async_client


def get_qdrant_client() -> QdrantClient:
    """Provides a singleton synchronous QdrantClient with automatic local disk fallback."""
    global _sync_client
    if _sync_client is None:
        _sync_client = _create_qdrant_client(QdrantClient)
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
