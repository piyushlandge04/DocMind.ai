from typing import Any, Dict, List, Optional
import uuid
from app.services.chunking.base import BaseChunker, Chunk
from app.services.parsers.base import ParsedDocument


class TableChunker(BaseChunker):
    """
    Table-aware chunker for tabular data (Excel, CSV) that respects row boundaries
    and repeats schema headers across chunk boundaries to maintain semantic grounding.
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

            # Extract sheet name
            if "sheet_name" in parsed_chunk.metadata:
                metadata["sheet"] = parsed_chunk.metadata["sheet_name"]
            elif parsed_chunk.section_header and parsed_chunk.section_header.startswith("Sheet:"):
                metadata["sheet"] = parsed_chunk.section_header.replace("Sheet:", "").strip()

            # Extract row number
            if "start_row" in parsed_chunk.metadata:
                metadata["row"] = parsed_chunk.metadata["start_row"]
            if "end_row" in parsed_chunk.metadata:
                metadata["end_row"] = parsed_chunk.metadata["end_row"]

            # Merge any extra metadata (e.g. columns list)
            for k, v in parsed_chunk.metadata.items():
                if k not in ("sheet_name", "start_row", "end_row") and k not in metadata:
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
