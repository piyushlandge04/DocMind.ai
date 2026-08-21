from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
import uuid
from pydantic import BaseModel, ConfigDict, Field
from app.services.parsers.base import ParsedDocument


class Chunk(BaseModel):
    """
    Standardized, self-contained RAG Chunk object ready for vectorization and PostgreSQL storage.
    """

    chunk_id: uuid.UUID = Field(default_factory=uuid.uuid4, description="Unique chunk UUID (used as Qdrant vector point ID)")
    document_id: Optional[uuid.UUID] = Field(default=None, description="Reference to parent Document UUID")
    text: str = Field(description="Normalized chunk text passed to embedding model and LLM prompt")
    chunk_index: int = Field(default=0, description="Sequential position in document")
    token_count: int = Field(default=0, description="Estimated or exact token count")
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Preserved metadata: page, sheet, row, slide, filename, file_type, etc.",
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "chunk_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "document_id": "7ec7b6ea-decc-4951-bd12-f7dc83e0f5ea",
                "text": "The quarterly sales exceeded target by 14% across all regions.",
                "metadata": {
                    "page": 5,
                    "sheet": "Sales",
                    "filename": "quarterly_report.xlsx",
                    "file_type": "xlsx",
                },
            }
        },
    )


class BaseChunker(ABC):
    """Abstract interface for all format-specific chunkers."""

    @abstractmethod
    def chunk(
        self,
        parsed_doc: ParsedDocument,
        document_id: Optional[uuid.UUID] = None,
        chunk_size: int = 512,
        chunk_overlap: int = 64,
    ) -> List[Chunk]:
        """Splits a ParsedDocument into a list of normalized Chunk instances."""
        pass
