import logging
import os
import socket
from pathlib import Path
from typing import Any, Dict, Optional
from qdrant_client import AsyncQdrantClient, QdrantClient
from app.config.settings import settings

logger = logging.getLogger("rag_chatbot.vector_store")

_async_client: Optional[AsyncQdrantClient] = None
_sync_client: Optional[QdrantClient] = None


def is_port_open(host: str, port: int, timeout: float = 0.5) -> bool:
    """Checks if a TCP port is currently open and reachable."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except Exception:
        return False


def get_async_qdrant_client() -> AsyncQdrantClient:
    """Provides a singleton AsyncQdrantClient instance with automatic in-memory fallback."""
    global _async_client
    if _async_client is None:
        host = settings.QDRANT_HOST
        port = settings.QDRANT_PORT
        if host in ("localhost", "127.0.0.1") and not is_port_open(host, port):
            logger.info(f"Qdrant server not running at {host}:{port}. Using high-speed in-memory Qdrant engine.")
            _async_client = AsyncQdrantClient(location=":memory:")
        else:
            logger.info(f"Connecting AsyncQdrantClient to {host}:{port}...")
            _async_client = AsyncQdrantClient(
                host=host,
                port=port,
                api_key=settings.QDRANT_API_KEY if settings.QDRANT_API_KEY else None,
                timeout=30.0,
                check_compatibility=False,
            )
    return _async_client


def get_qdrant_client() -> QdrantClient:
    """Provides a singleton synchronous QdrantClient instance with automatic in-memory fallback."""
    global _sync_client
    if _sync_client is None:
        host = settings.QDRANT_HOST
        port = settings.QDRANT_PORT
        if host in ("localhost", "127.0.0.1") and not is_port_open(host, port):
            logger.info(f"Qdrant server not running at {host}:{port}. Using high-speed in-memory Qdrant engine.")
            _sync_client = QdrantClient(location=":memory:")
        else:
            logger.info(f"Connecting QdrantClient to {host}:{port}...")
            _sync_client = QdrantClient(
                host=host,
                port=port,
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
