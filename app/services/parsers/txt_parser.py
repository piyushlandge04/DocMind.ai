import os
from typing import Any, List
from app.services.parsers.base import BaseDocumentParser, ParsedChunk, ParsedDocument


class TXTParser(BaseDocumentParser):
    """Plain text parser supporting paragraph segmentation and encoding fallbacks."""

    def parse_sync(self, file_path: str, **kwargs: Any) -> ParsedDocument:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Text file not found at: {file_path}")

        filename = os.path.basename(file_path)

        # Read with UTF-8, fallback to Latin-1
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
        except UnicodeDecodeError:
            with open(file_path, "r", encoding="latin-1", errors="replace") as f:
                content = f.read()

        # Split into paragraphs by double newlines
        paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]

        chunks: List[ParsedChunk] = []
        if not paragraphs:
            # Fallback for single continuous block
            if content.strip():
                paragraphs = [content.strip()]

        for idx, para in enumerate(paragraphs):
            chunks.append(
                ParsedChunk(
                    content=para,
                    chunk_index=idx,
                    section_header=f"Paragraph {idx + 1}",
                    metadata={
                        "paragraph_index": idx,
                        "char_count": len(para),
                    },
                )
            )

        return ParsedDocument(
            filename=filename,
            file_type="txt",
            total_chunks=len(chunks),
            metadata={
                "char_count": len(content),
                "paragraph_count": len(chunks),
            },
            chunks=chunks,
        )
