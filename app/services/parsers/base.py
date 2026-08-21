from abc import ABC, abstractmethod
import asyncio
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class ParsedChunk(BaseModel):
    """Normalized text chunk extracted by any format-specific document parser."""

    content: str = Field(description="Extracted clean text content for embedding & RAG context")
    chunk_index: int = Field(default=0, description="Sequential chunk position in document")
    page_number: Optional[int] = Field(default=None, description="1-based page number (PDF/DOCX)")
    section_header: Optional[str] = Field(default=None, description="Surrounding heading, sheet name, or slide title")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Format-specific metadata (row_index, slide_number, etc.)")

    model_config = ConfigDict(from_attributes=True)


class ParsedDocument(BaseModel):
    """Normalized document representation output by all parsers."""

    filename: str
    file_type: str
    total_chunks: int = 0
    total_pages: Optional[int] = None
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Global document metadata")
    chunks: List[ParsedChunk] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)

    @property
    def full_text(self) -> str:
        """Convenience property returning combined text of all chunks."""
        return "\n\n".join(chunk.content for chunk in self.chunks if chunk.content.strip())


class BaseDocumentParser(ABC):
    """Abstract base class for all file format parsers."""

    @abstractmethod
    def parse_sync(self, file_path: str, **kwargs: Any) -> ParsedDocument:
        """Synchronously parses the document on disk into a normalized ParsedDocument."""
        pass

    async def parse(self, file_path: str, **kwargs: Any) -> ParsedDocument:
        """Asynchronously parses document by offloading CPU-bound tasks to default threadpool."""
        return await asyncio.to_thread(self.parse_sync, file_path, **kwargs)
