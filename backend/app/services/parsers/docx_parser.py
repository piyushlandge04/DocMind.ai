import os
from typing import Any, List
import docx
from app.services.parsers.base import BaseDocumentParser, ParsedChunk, ParsedDocument


class DOCXParser(BaseDocumentParser):
    """DOCX parser using python-docx, extracting structured paragraphs and tables."""

    def parse_sync(self, file_path: str, **kwargs: Any) -> ParsedDocument:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"DOCX file not found at: {file_path}")

        filename = os.path.basename(file_path)
        doc = docx.Document(file_path)
        chunks: List[ParsedChunk] = []
        chunk_idx = 0
        current_section = "Introduction"

        # 1. Parse Paragraphs (with heading style tracking)
        for para_idx, para in enumerate(doc.paragraphs):
            text = para.text.strip()
            if not text:
                continue

            # Update section header if paragraph is a heading
            if para.style and para.style.name.startswith("Heading"):
                current_section = text

            chunks.append(
                ParsedChunk(
                    content=text,
                    chunk_index=chunk_idx,
                    section_header=current_section,
                    metadata={
                        "paragraph_index": para_idx,
                        "style": para.style.name if para.style else "Normal",
                        "is_heading": bool(para.style and para.style.name.startswith("Heading")),
                    },
                )
            )
            chunk_idx += 1

        # 2. Parse Tables into structured Markdown table representations
        for table_idx, table in enumerate(doc.tables):
            table_rows = []
            for row in table.rows:
                row_data = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                table_rows.append(row_data)

            if table_rows:
                # Format as markdown table
                headers = table_rows[0]
                header_line = "| " + " | ".join(headers) + " |"
                separator_line = "| " + " | ".join(["---"] * len(headers)) + " |"
                data_lines = ["| " + " | ".join(r) + " |" for r in table_rows[1:]]
                table_markdown = "\n".join([header_line, separator_line] + data_lines)

                chunks.append(
                    ParsedChunk(
                        content=f"[Table {table_idx + 1}]\n{table_markdown}",
                        chunk_index=chunk_idx,
                        section_header=f"Table {table_idx + 1}",
                        metadata={
                            "table_index": table_idx,
                            "row_count": len(table_rows),
                            "col_count": len(headers),
                        },
                    )
                )
                chunk_idx += 1

        return ParsedDocument(
            filename=filename,
            file_type="docx",
            total_chunks=len(chunks),
            metadata={
                "paragraph_count": len(doc.paragraphs),
                "table_count": len(doc.tables),
            },
            chunks=chunks,
        )
