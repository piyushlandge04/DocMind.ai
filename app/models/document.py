import enum
import uuid
from typing import Any, Dict, List, Optional
from sqlalchemy import BigInteger, Enum, ForeignKey, Index, Integer, String, Text, JSON, Uuid
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base, TimestampMixin, UUIDMixin

UUID_TYPE = Uuid(as_uuid=True).with_variant(PG_UUID(as_uuid=True), "postgresql")
JSON_TYPE = JSON().with_variant(JSONB, "postgresql")


class DocumentStatus(str, enum.Enum):
    """Document processing lifecycle states."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class FileType(str, enum.Enum):
    """Supported file formats for universal document ingestion."""
    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"
    XLS = "xls"
    CSV = "csv"
    TXT = "txt"
    JSON = "json"
    MARKDOWN = "md"
    PPTX = "pptx"
    OTHER = "other"


class Document(Base, UUIDMixin, TimestampMixin):
    """Stores uploaded document metadata, binary storage locations, and ingestion status."""

    __tablename__ = "documents"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID_TYPE,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
        index=True,
        comment="Unique internal storage filename (UUID-prefixed)",
    )
    original_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Original name of the uploaded file",
    )
    file_type: Mapped[FileType] = mapped_column(
        Enum(FileType, name="file_type_enum", create_type=True),
        nullable=False,
        index=True,
    )
    mime_type: Mapped[str] = mapped_column(
        String(127),
        nullable=False,
    )
    file_size: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        comment="Size of the file in bytes",
    )
    storage_path: Mapped[str] = mapped_column(
        String(1024),
        nullable=False,
        comment="Local filesystem path or object storage URI",
    )
    status: Mapped[DocumentStatus] = mapped_column(
        Enum(DocumentStatus, name="document_status_enum", create_type=True),
        default=DocumentStatus.PENDING,
        nullable=False,
        index=True,
    )
    page_count: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Total pages (PDF), slides (PPTX), or sheets (Excel)",
    )
    file_metadata: Mapped[Dict[str, Any]] = mapped_column(
        JSON_TYPE,
        default=dict,
        nullable=False,
        comment="Extracted metadata (sheet names, authors, parse errors, encoding)",
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="documents",
    )
    chunks: Mapped[List["DocumentChunk"]] = relationship(
        "DocumentChunk",
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="DocumentChunk.chunk_index",
    )

    __table_args__ = (
        Index("ix_documents_user_status", "user_id", "status"),
        Index("ix_documents_user_file_type", "user_id", "file_type"),
    )

    def __repr__(self) -> str:
        return f"<Document id={self.id} filename={self.filename} status={self.status}>"


class DocumentChunk(Base, UUIDMixin, TimestampMixin):
    """Relational representation of text chunks indexed in the Qdrant vector store."""

    __tablename__ = "document_chunks"

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID_TYPE,
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Sequential chunk index within original document",
    )
    qdrant_point_id: Mapped[uuid.UUID] = mapped_column(
        UUID_TYPE,
        nullable=False,
        unique=True,
        index=True,
        comment="UUID matching Qdrant vector point ID",
    )
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Clean chunk text used for embedding & LLM context",
    )
    token_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Number of tokens in chunk",
    )
    chunk_metadata: Mapped[Dict[str, Any]] = mapped_column(
        JSON_TYPE,
        default=dict,
        nullable=False,
        comment="Contextual metadata: page_number, section_header, row_index, slide_number",
    )

    # Relationships
    document: Mapped["Document"] = relationship(
        "Document",
        back_populates="chunks",
    )

    __table_args__ = (
        Index("ix_chunks_doc_index", "document_id", "chunk_index"),
    )

    def __repr__(self) -> str:
        return f"<DocumentChunk id={self.id} doc_id={self.document_id} index={self.chunk_index}>"
