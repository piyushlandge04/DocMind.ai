from functools import lru_cache
from typing import List, Set, Union, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application Settings
    APP_NAME: str = "DocMind.AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_STR: str = "/api/v1"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # CORS Settings
    ALLOWED_ORIGINS: Union[List[str], str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    # Storage & Upload Settings
    UPLOAD_DIR: str = "storage/uploads"
    MAX_FILE_SIZE_BYTES: int = 52428800  # 50 MB
    ALLOWED_EXTENSIONS: Set[str] = {
        "pdf",
        "docx",
        "xlsx",
        "xls",
        "csv",
        "txt",
        "json",
        "md",
        "pptx",
    }

    # RAG Chunking Settings
    DEFAULT_CHUNK_SIZE: int = 512
    DEFAULT_CHUNK_OVERLAP: int = 64

    # PostgreSQL Database Credentials
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres_password"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "rag_chatbot_db"

    # Async Database URL (defaults to psycopg driver)
    DATABASE_URL: str = Field(
        default="postgresql+psycopg://postgres:postgres_password@localhost:5432/rag_chatbot_db"
    )
    DATABASE_URL_UNPOOLED: Optional[str] = None

    # Neon Branch Metadata
    NEON_BRANCH: Optional[str] = None
    NEON_BRANCH_ID: Optional[str] = None
    NEON_FUNCTION_HOST_SUFFIX: Optional[str] = None

    # Connection Pooling Configuration
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 3600
    DB_POOL_PRE_PING: bool = True
    DB_ECHO: bool = False

    @staticmethod
    def _normalize_psycopg_url(url: str) -> str:
        """Ensures PostgreSQL URLs use the psycopg3 driver required by SQLAlchemy async/sync."""
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://"):]
        if url.startswith("postgresql+asyncpg://"):
            return "postgresql+psycopg://" + url[len("postgresql+asyncpg://"):]
        return url

    @property
    def async_database_url(self) -> str:
        """Returns pooled async psycopg URL for application runtime."""
        return self._normalize_psycopg_url(self.DATABASE_URL)

    @property
    def migration_database_url(self) -> str:
        """Returns direct (unpooled) psycopg URL for Alembic schema migrations."""
        return self._normalize_psycopg_url(self.DATABASE_URL_UNPOOLED or self.DATABASE_URL)

    @property
    def sync_database_url(self) -> str:
        """Returns standard synchronous psycopg URL for Alembic or sync scripts."""
        return self.migration_database_url

    # Qdrant Vector Database
    QDRANT_URL: str = ""
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_API_KEY: str = ""
    QDRANT_COLLECTION: str = "rag_documents"

    # AI, Embeddings & RAG Retrieval
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: Optional[str] = None
    EMBEDDING_MODEL: str = "BAAI/bge-m3"
    EMBEDDING_DEVICE: str = "cpu"  # 'cpu', 'cuda', 'mps', or 'auto'
    EMBEDDING_BATCH_SIZE: int = 32
    EMBEDDING_DIMENSION: int = 1024
    EMBEDDING_NORMALIZE: bool = True
    DEFAULT_TOP_K: int = 8
    DEFAULT_SIMILARITY_THRESHOLD: float = 0.32

    # LLM Generation Configuration
    LLM_MODEL: str = "gpt-4o"
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 4096

    # Security
    SECRET_KEY: str = "your-super-secret-jwt-key-change-in-production-min-32-chars"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # Logging
    LOG_LEVEL: str = "INFO"


@lru_cache()
def get_settings() -> Settings:
    """Cached singleton instance of Settings."""
    return Settings()


settings = get_settings()
