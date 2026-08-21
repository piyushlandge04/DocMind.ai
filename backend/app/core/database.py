# Backward-compatibility alias pointing to app.db
from app.db.base import Base, TimestampMixin, UUIDMixin, metadata
from app.db.database import (
    check_database_connection,
    close_db_connection,
    create_db_engine,
    engine,
)
from app.db.session import (
    async_session_factory,
    get_db,
    get_db_context,
)

__all__ = [
    "Base",
    "metadata",
    "UUIDMixin",
    "TimestampMixin",
    "engine",
    "create_db_engine",
    "check_database_connection",
    "close_db_connection",
    "async_session_factory",
    "get_db",
    "get_db_context",
]
