from typing import Any, Dict, List, Optional
import uuid
from app.services.chunking.base import BaseChunker, Chunk
from app.services.parsers.base import ParsedDocument


class JSONChunker(BaseChunker):
    """
    JSON chunker that preserves atomic structured records and nested schema paths
    without cutting through individual JSON objects.
    """

    def chunk(
        self,
        parsed_doc: ParsedDocument,
        document_id: Optional[uuid.UUID] = None,
        chunk_size: int = 512,
        chunk_overlap: int = 64,
    ) -> List[Chunk]:
        final_chunks: List[Chunk] = []

        for idx, parsed_chunk in enumerate(parsed_doc.chunks):
            content = parsed_chunk.content.strip()
            if not content:
                continue

            metadata: Dict[str, Any] = {
                "filename": parsed_doc.filename,
                "file_type": parsed_doc.file_type,
            }

            if parsed_chunk.section_header:
                metadata["section"] = parsed_chunk.section_header

            for k, v in parsed_chunk.metadata.items():
                if k not in metadata:
                    metadata[k] = v

            final_chunks.append(
                Chunk(
                    chunk_id=uuid.uuid4(),
                    document_id=document_id,
                    text=content,
                    chunk_index=idx,
                    token_count=max(1, len(content) // 4),
                    metadata=metadata,
                )
            )

        return final_chunks
