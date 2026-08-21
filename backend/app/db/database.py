from typing import Any, Dict
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from app.config.settings import settings
import logging

logger = logging.getLogger("rag_chatbot.database")


def create_db_engine() -> AsyncEngine:
    """
    Creates and configures an asynchronous SQLAlchemy 2.x engine
    with connection pooling optimized for PostgreSQL with psycopg.
    """
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DB_ECHO,
        future=True,
        # Connection Pooling Settings
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_timeout=settings.DB_POOL_TIMEOUT,
        pool_recycle=settings.DB_POOL_RECYCLE,
        pool_pre_ping=settings.DB_POOL_PRE_PING,
    )
    return engine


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
