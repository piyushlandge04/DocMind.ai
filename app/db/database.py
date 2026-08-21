import logging
import os
import socket
from typing import Any, Dict
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from app.config.settings import settings

logger = logging.getLogger("rag_chatbot.database")


def is_postgres_server_online(host: str, port: int, timeout: float = 0.3) -> bool:
    """Quick socket probe to check if PostgreSQL daemon is accepting connections."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, int(port)))
        sock.close()
        return result == 0
    except Exception:
        return False


def create_db_engine() -> AsyncEngine:
    """
    Creates and configures an asynchronous SQLAlchemy 2.x engine.
    Automatically connects to PostgreSQL if available, or seamlessly falls back
    to a local persistent SQLite database for 100% reliable zero-configuration operation.
    """
    db_url = settings.DATABASE_URL
    is_postgres = "postgresql" in db_url

    if is_postgres and not is_postgres_server_online(settings.POSTGRES_HOST, settings.POSTGRES_PORT):
        os.makedirs("data", exist_ok=True)
        fallback_url = "sqlite+aiosqlite:///data/docmind.db"
        logger.info(
            f"PostgreSQL server not reachable at {settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}. "
            f"Using local persistent SQLite database at '{fallback_url}'."
        )
        return create_async_engine(fallback_url, echo=settings.DB_ECHO, future=True)

    if is_postgres:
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

    return create_async_engine(db_url, echo=settings.DB_ECHO, future=True)


# Global database engine instance
engine: AsyncEngine = create_db_engine()


async def check_database_connection() -> Dict[str, Any]:
    """
    Pings the active database to verify connectivity and version.
    """
    try:
        async with engine.connect() as connection:
            result = await connection.execute(text("SELECT 1;"))
            result.scalar()
            is_sqlite = "sqlite" in str(engine.url)
            return {
                "status": "connected",
                "database": "sqlite_local" if is_sqlite else settings.POSTGRES_DB,
                "engine": str(engine.url.drivername),
                "host": "localhost",
            }
    except Exception as exc:
        logger.error(f"Database connection check failed: {exc}", exc_info=True)
        return {
            "status": "disconnected",
            "error": str(exc),
        }


async def close_db_connection() -> None:
    """Disposes all connections in the database connection pool."""
    logger.info("Disposing database connection pool...")
    await engine.dispose()
    logger.info("Database connection pool disposed.")
