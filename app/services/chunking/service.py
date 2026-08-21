from typing import List, Optional
import uuid
from app.config.settings import settings
from app.services.base import BaseService
from app.services.chunking.base import BaseChunker, Chunk
from app.services.chunking.json_chunker import JSONChunker
from app.services.chunking.table_chunker import TableChunker
from app.services.chunking.text_chunker import TextChunker
from app.services.parsers.base import ParsedDocument


class ChunkingService(BaseService):
    """
    Unified chunking service orchestrating format-aware chunking strategies
    with configurable chunk size, overlap, and deep metadata preservation.
    """

    def __init__(
        self,
        default_chunk_size: int = settings.DEFAULT_CHUNK_SIZE,
        default_chunk_overlap: int = settings.DEFAULT_CHUNK_OVERLAP,
    ):
        self.default_chunk_size = default_chunk_size
        self.default_chunk_overlap = default_chunk_overlap
        self._text_chunker = TextChunker()
        self._table_chunker = TableChunker()
        self._json_chunker = JSONChunker()

    def get_chunker_for_file_type(self, file_type: str) -> BaseChunker:
        """Resolves the specialized chunker instance based on file format."""
        clean_type = file_type.lower().lstrip(".")
        if clean_type in ("xlsx", "xls", "csv"):
            return self._table_chunker
        elif clean_type == "json":
            return self._json_chunker
        else:
            # PDF, DOCX, Markdown, TXT, PPTX
            return self._text_chunker

    def chunk_document(
        self,
        parsed_doc: ParsedDocument,
        document_id: Optional[uuid.UUID] = None,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ) -> List[Chunk]:
        """
        Chunks a ParsedDocument into normalized, vector-ready Chunk objects.

        Args:
            parsed_doc: ParsedDocument produced by the parser layer.
            document_id: Relational document UUID (for Postgres and Qdrant linking).
            chunk_size: Optional override for chunk size (in characters/tokens).
            chunk_overlap: Optional override for chunk overlap.

        Returns:
            List[Chunk]: Formatted, metadata-enriched chunks.
        """
        size = chunk_size if chunk_size is not None else self.default_chunk_size
        overlap = chunk_overlap if chunk_overlap is not None else self.default_chunk_overlap

        chunker = self.get_chunker_for_file_type(parsed_doc.file_type)
        chunks = chunker.chunk(
            parsed_doc=parsed_doc,
            document_id=document_id,
            chunk_size=size,
            chunk_overlap=overlap,
        )

        return chunks
