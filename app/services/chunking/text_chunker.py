from typing import Any, Dict, List, Optional
import uuid
from app.services.chunking.base import BaseChunker, Chunk
from app.services.parsers.base import ParsedDocument


class TextChunker(BaseChunker):
    """
    Recursive character text chunker for prose and structured documents
    (PDF, DOCX, Markdown, Plain Text, PPTX).
    """

    SEPARATORS = ["\n\n", "\n", ". ", "! ", "? ", "; ", ", ", " ", ""]

    def chunk(
        self,
        parsed_doc: ParsedDocument,
        document_id: Optional[uuid.UUID] = None,
        chunk_size: int = 512,
        chunk_overlap: int = 64,
    ) -> List[Chunk]:
        """
        Splits parsed document chunks into size-bounded chunks while preserving
        page boundaries, headings, slide numbers, and overlap.
        """
        final_chunks: List[Chunk] = []
        global_index = 0

        for parsed_chunk in parsed_doc.chunks:
            text = parsed_chunk.content.strip()
            if not text:
                continue

            # If text fits within chunk size limit, keep it as an atomic chunk
            if len(text) <= chunk_size:
                metadata = self._build_metadata(parsed_doc, parsed_chunk)
                final_chunks.append(
                    Chunk(
                        chunk_id=uuid.uuid4(),
                        document_id=document_id,
                        text=text,
                        chunk_index=global_index,
                        token_count=self._estimate_tokens(text),
                        metadata=metadata,
                    )
                )
                global_index += 1
            else:
                # Sub-split long text recursively
                sub_texts = self._recursive_split(
                    text=text,
                    max_size=chunk_size,
                    overlap=chunk_overlap,
                )
                for sub_idx, sub_text in enumerate(sub_texts):
                    sub_text = sub_text.strip()
                    if not sub_text:
                        continue
                    metadata = self._build_metadata(parsed_doc, parsed_chunk)
                    metadata["sub_chunk_index"] = sub_idx
                    final_chunks.append(
                        Chunk(
                            chunk_id=uuid.uuid4(),
                            document_id=document_id,
                            text=sub_text,
                            chunk_index=global_index,
                            token_count=self._estimate_tokens(sub_text),
                            metadata=metadata,
                        )
                    )
                    global_index += 1

        return final_chunks

    def _recursive_split(self, text: str, max_size: int, overlap: int) -> List[str]:
        """Splits text recursively using prioritized separators to maintain semantic coherence."""
        chunks: List[str] = []

        def _split(text_to_split: str, sep_idx: int = 0) -> List[str]:
            if len(text_to_split) <= max_size or sep_idx >= len(self.SEPARATORS):
                return [text_to_split]

            sep = self.SEPARATORS[sep_idx]
            if sep == "":
                # Hard character slice
                return [text_to_split[i : i + max_size] for i in range(0, len(text_to_split), max_size - overlap)]

            splits = text_to_split.split(sep)
            result: List[str] = []
            current_buffer = ""

            for part in splits:
                candidate = (current_buffer + sep + part) if current_buffer else part
                if len(candidate) <= max_size:
                    current_buffer = candidate
                else:
                    if current_buffer:
                        result.append(current_buffer)
                        # Keep overlap from tail of current buffer
                        overlap_text = current_buffer[-overlap:] if overlap > 0 else ""
                        current_buffer = (overlap_text + sep + part).strip() if overlap_text else part
                    else:
                        # Part itself exceeds max_size, recurse with next separator
                        sub_parts = _split(part, sep_idx + 1)
                        result.extend(sub_parts)
                        current_buffer = ""

            if current_buffer:
                result.append(current_buffer)

            return result

        return _split(text)

    def _build_metadata(self, parsed_doc: ParsedDocument, parsed_chunk: Any) -> Dict[str, Any]:
        """Constructs unified metadata payload."""
        meta: Dict[str, Any] = {
            "filename": parsed_doc.filename,
            "file_type": parsed_doc.file_type,
        }

        # Preserve page number (PDF/DOCX)
        if parsed_chunk.page_number is not None:
            meta["page"] = parsed_chunk.page_number

        # Preserve section header
        if parsed_chunk.section_header:
            meta["section"] = parsed_chunk.section_header

        # Format-specific metadata
        if parsed_chunk.metadata:
            if "slide_number" in parsed_chunk.metadata:
                meta["slide"] = parsed_chunk.metadata["slide_number"]
            if "sheet_name" in parsed_chunk.metadata:
                meta["sheet"] = parsed_chunk.metadata["sheet_name"]
            if "start_row" in parsed_chunk.metadata:
                meta["row"] = parsed_chunk.metadata["start_row"]

            # Merge remaining non-duplicate items
            for k, v in parsed_chunk.metadata.items():
                if k not in meta and k not in ("slide_number", "sheet_name", "start_row", "page_number"):
                    meta[k] = v

        return meta

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        """Estimates token count (~4 characters per token)."""
        return max(1, len(text) // 4)
