import os
from typing import Any, List
import pptx
from app.services.parsers.base import BaseDocumentParser, ParsedChunk, ParsedDocument


class PPTXParser(BaseDocumentParser):
    """PPTX presentation parser extracting slide titles, body text, tables, and notes."""

    def parse_sync(self, file_path: str, **kwargs: Any) -> ParsedDocument:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PPTX file not found at: {file_path}")

        filename = os.path.basename(file_path)
        prs = pptx.Presentation(file_path)

        chunks: List[ParsedChunk] = []
        total_slides = len(prs.slides)

        for slide_idx, slide in enumerate(prs.slides, start=1):
            slide_title = f"Slide {slide_idx}"
            slide_texts: List[str] = []

            # 1. Traverse all shapes on the slide
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for paragraph in shape.text_frame.paragraphs:
                        text = paragraph.text.strip()
                        if text:
                            slide_texts.append(text)
                elif shape.has_table:
                    # Extract table content
                    table_rows = []
                    for row in shape.table.rows:
                        row_data = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                        table_rows.append(" | ".join(row_data))
                    if table_rows:
                        slide_texts.append("[Table]\n" + "\n".join(table_rows))

            # 2. Extract speaker notes if present
            notes_text = ""
            if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                notes_text = slide.notes_slide.notes_text_frame.text.strip()

            if slide_texts:
                slide_title = slide_texts[0]  # First line is typically slide title

            combined_content = "\n".join(slide_texts)
            if notes_text:
                combined_content += f"\n\n[Speaker Notes]:\n{notes_text}"

            if combined_content.strip():
                chunks.append(
                    ParsedChunk(
                        content=f"[Slide {slide_idx}: {slide_title}]\n{combined_content}",
                        chunk_index=len(chunks),
                        page_number=slide_idx,
                        section_header=f"Slide {slide_idx}: {slide_title}",
                        metadata={
                            "slide_number": slide_idx,
                            "total_slides": total_slides,
                            "has_notes": bool(notes_text),
                            "shape_count": len(slide.shapes),
                        },
                    )
                )

        return ParsedDocument(
            filename=filename,
            file_type="pptx",
            total_chunks=len(chunks),
            total_pages=total_slides,
            metadata={
                "total_slides": total_slides,
            },
            chunks=chunks,
        )
