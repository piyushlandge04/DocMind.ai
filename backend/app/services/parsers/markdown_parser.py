import os
from typing import Any, List
from app.services.parsers.base import BaseDocumentParser, ParsedChunk, ParsedDocument


class MarkdownParser(BaseDocumentParser):
    """Markdown parser that splits on header boundaries (#, ##, ###) while preserving section context."""

    def parse_sync(self, file_path: str, **kwargs: Any) -> ParsedDocument:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Markdown file not found at: {file_path}")

        filename = os.path.basename(file_path)

        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()

        chunks: List[ParsedChunk] = []
        current_section = "Overview"
        current_lines: List[str] = []
        chunk_idx = 0

        for line_idx, line in enumerate(lines):
            stripped = line.strip()

            # Check for Markdown Header (#, ##, ###)
            if stripped.startswith("#"):
                # Flush existing buffer before starting new section
                if current_lines:
                    text_block = "".join(current_lines).strip()
                    if text_block:
                        chunks.append(
                            ParsedChunk(
                                content=text_block,
                                chunk_index=chunk_idx,
                                section_header=current_section,
                                metadata={
                                    "section": current_section,
                                    "line_count": len(current_lines),
                                },
                            )
                        )
                        chunk_idx += 1
                        current_lines = []

                # Update current section header
                current_section = stripped.lstrip("#").strip()

            current_lines.append(line)

        # Flush final section
        if current_lines:
            text_block = "".join(current_lines).strip()
            if text_block:
                chunks.append(
                    ParsedChunk(
                        content=text_block,
                        chunk_index=chunk_idx,
                        section_header=current_section,
                        metadata={
                            "section": current_section,
                            "line_count": len(current_lines),
                        },
                    )
                )

        return ParsedDocument(
            filename=filename,
            file_type="md",
            total_chunks=len(chunks),
            metadata={
                "total_lines": len(lines),
            },
            chunks=chunks,
        )
