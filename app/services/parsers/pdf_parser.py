import os
from typing import Any, List
import fitz  # PyMuPDF
from app.services.parsers.base import BaseDocumentParser, ParsedChunk, ParsedDocument


class PDFParser(BaseDocumentParser):
    """PDF document parser using PyMuPDF (fitz) with page number preservation."""

    def parse_sync(self, file_path: str, **kwargs: Any) -> ParsedDocument:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF file not found at: {file_path}")

        filename = os.path.basename(file_path)
        chunks: List[ParsedChunk] = []
        doc_metadata = {}

        chunk_idx = 0
        with fitz.open(file_path) as pdf_doc:
            total_pages = len(pdf_doc)
            doc_metadata = {
                "format": pdf_doc.metadata.get("format", "PDF"),
                "title": pdf_doc.metadata.get("title") or "",
                "author": pdf_doc.metadata.get("author") or "",
                "page_count": total_pages,
                "is_encrypted": pdf_doc.is_encrypted,
            }

            for page_idx in range(total_pages):
                page = pdf_doc[page_idx]
                page_num = page_idx + 1  # 1-indexed

                # Extract text preserving reading order
                text = page.get_text("text").strip()

                if text:
                    chunks.append(
                        ParsedChunk(
                            content=text,
                            chunk_index=chunk_idx,
                            page_number=page_num,
                            section_header=f"Page {page_num}",
                            metadata={
                                "page_number": page_num,
                                "total_pages": total_pages,
                                "char_count": len(text),
                            },
                        )
                    )
                    chunk_idx += 1

        return ParsedDocument(
            filename=filename,
            file_type="pdf",
            total_chunks=len(chunks),
            total_pages=doc_metadata.get("page_count", len(chunks)),
            metadata=doc_metadata,
            chunks=chunks,
        )
