import os
import socket
from pathlib import Path
from typing import Any, Dict
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from app.config.settings import settings
import logging

logger = logging.getLogger("rag_chatbot.database")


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


def create_db_engine() -> AsyncEngine:
    """
    Creates and configures an asynchronous SQLAlchemy 2.x engine.
    Uses PostgreSQL if available, otherwise seamlessly falls back to embedded SQLite.
    """
    db_url = settings.DATABASE_URL

    # If configured for PostgreSQL but port is not open and not in production, fallback to SQLite
    if "postgresql" in db_url and settings.APP_ENV != "production":
        host = settings.POSTGRES_HOST
        port = settings.POSTGRES_PORT
        if not is_port_open(host, port):
            data_dir = Path("data")
            data_dir.mkdir(parents=True, exist_ok=True)
            db_path = data_dir / "docmind.db"
            db_url = f"sqlite+aiosqlite:///{db_path.absolute()}"
            logger.info(f"PostgreSQL server not detected at {host}:{port}. Using local SQLite database at '{db_url}'.")
            return create_async_engine(db_url, echo=settings.DB_ECHO, future=True)

    if "sqlite" in db_url:
        return create_async_engine(db_url, echo=settings.DB_ECHO, future=True)

    return create_async_engine(
        db_url,
        echo=settings.DB_ECHO,
        future=True,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_timeout=settings.DB_POOL_TIMEOUT,
        pool_recycle=settings.DB_POOL_RECYCLE,
        pool_pre_ping=settings.DB_POOL_PRE_PING,
    )


# Global database engine instance
engine: AsyncEngine = create_db_engine()


async def check_database_connection() -> Dict[str, Any]:
    """
    Pings the PostgreSQL database with 'SELECT 1' to verify connectivity,
    database version, and active connection latency.
    """
    try:
        async with engine.connect() as connection:
            result = await connection.execute(text("SELECT version();"))
            db_version = result.scalar()
            return {
                "status": "connected",
                "database": settings.POSTGRES_DB,
                "host": settings.POSTGRES_HOST,
                "port": settings.POSTGRES_PORT,
                "version": db_version,
            }
    except Exception as exc:
        logger.error(f"Database connection check failed: {exc}", exc_info=True)
        return {
            "status": "disconnected",
            "database": settings.POSTGRES_DB,
            "host": settings.POSTGRES_HOST,
            "port": settings.POSTGRES_PORT,
            "error": str(exc),
        }


async def close_db_connection() -> None:
    """Disposes all connections in the connection pool."""
    logger.info("Disposing PostgreSQL connection pool...")
    await engine.dispose()
    logger.info("PostgreSQL connection pool disposed.")
