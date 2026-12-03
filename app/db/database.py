import logging
import os
import socket
from typing import Any, Dict
from urllib.parse import urlparse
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
    Connects directly to remote PostgreSQL/Neon instances (using pooled DATABASE_URL)
    or local PostgreSQL if running, with local SQLite fallback only for unreachable local dev DBs.
    """
    db_url = settings.async_database_url
    is_postgres = "postgresql" in db_url

    if is_postgres:
        parsed = urlparse(db_url.replace("postgresql+psycopg://", "postgresql://"))
        target_host = parsed.hostname or settings.POSTGRES_HOST
        target_port = parsed.port or settings.POSTGRES_PORT
        is_local = target_host in ("localhost", "127.0.0.1", "::1")
        probe_timeout = 0.3 if is_local else 1.5

        if (is_local or settings.APP_ENV == "development") and not is_postgres_server_online(target_host, target_port, timeout=probe_timeout):
            os.makedirs("data", exist_ok=True)
            fallback_url = "sqlite+aiosqlite:///data/docmind.db"
            logger.info(
                f"PostgreSQL server not reachable at {target_host}:{target_port}. "
                f"Using local persistent SQLite database at '{fallback_url}'."
            )
            return create_async_engine(fallback_url, echo=settings.DB_ECHO, future=True)

        logger.info(f"Connecting SQLAlchemy async engine to PostgreSQL host '{target_host}'...")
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
                "database": "sqlite_local" if is_sqlite else (engine.url.database or settings.POSTGRES_DB),
                "engine": str(engine.url.drivername),
                "host": "localhost" if is_sqlite else (engine.url.host or settings.POSTGRES_HOST),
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
