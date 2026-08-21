import json
import os
import tempfile
import uuid
import docx
import fitz
import pandas as pd
import pptx
import pytest
from app.services.chunking.base import Chunk
from app.services.chunking.service import ChunkingService
from app.services.parsers.factory import ParserFactory


@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


def test_pdf_chunking_preserves_page_metadata(temp_dir):
    """Verify PDF chunking preserves page numbers, document_id, filename, and file_type."""
    pdf_path = os.path.join(temp_dir, "quarterly_report.pdf")
    doc = fitz.open()

    page1 = doc.new_page()
    page1.insert_text((50, 50), "Page 1: Executive Summary on AI growth and strategy.")
    page2 = doc.new_page()
    page2.insert_text((50, 50), "Page 2: Financial metrics showing 35% ARR growth.")
    doc.save(pdf_path)
    doc.close()

    parsed_doc = ParserFactory.parse_file_sync(pdf_path)
    doc_id = uuid.uuid4()

    chunker_service = ChunkingService()
    chunks = chunker_service.chunk_document(parsed_doc, document_id=doc_id)

    assert len(chunks) == 2
    for chunk in chunks:
        assert chunk.document_id == doc_id
        assert chunk.chunk_id is not None
        assert chunk.metadata["filename"] == "quarterly_report.pdf"
        assert chunk.metadata["file_type"] == "pdf"

    assert chunks[0].metadata["page"] == 1
    assert "Executive Summary" in chunks[0].text
    assert chunks[1].metadata["page"] == 2
    assert "Financial metrics" in chunks[1].text


def test_excel_chunking_preserves_sheet_and_row_metadata(temp_dir):
    """Verify Excel chunking preserves sheet names, row numbers, and schema headers."""
    xlsx_path = os.path.join(temp_dir, "sales_q2.xlsx")
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        df1 = pd.DataFrame({"Product": ["Laptop Pro", "Wireless Mouse"], "Revenue": [120000, 4500]})
        df1.to_excel(writer, sheet_name="Sales", index=False)

    parsed_doc = ParserFactory.parse_file_sync(xlsx_path)
    doc_id = uuid.uuid4()

    chunker_service = ChunkingService()
    chunks = chunker_service.chunk_document(parsed_doc, document_id=doc_id)

    assert len(chunks) >= 1
    chunk = chunks[0]
    assert chunk.document_id == doc_id
    assert chunk.metadata["sheet"] == "Sales"
    assert "row" in chunk.metadata
    assert "Laptop Pro" in chunk.text
    assert "Schema: Product, Revenue" in chunk.text


def test_csv_chunking_preserves_row_metadata(temp_dir):
    """Verify CSV chunking preserves row indices and schema headers."""
    csv_path = os.path.join(temp_dir, "customers.csv")
    df = pd.DataFrame({"id": [101, 102], "name": ["Alice", "Bob"], "status": ["Active", "Trial"]})
    df.to_csv(csv_path, index=False)

    parsed_doc = ParserFactory.parse_file_sync(csv_path)
    doc_id = uuid.uuid4()

    chunker_service = ChunkingService()
    chunks = chunker_service.chunk_document(parsed_doc, document_id=doc_id)

    assert len(chunks) == 1
    chunk = chunks[0]
    assert chunk.document_id == doc_id
    assert chunk.metadata["file_type"] == "csv"
    assert "row" in chunk.metadata
    assert "CSV Schema: id, name, status" in chunk.text
    assert "Alice" in chunk.text


def test_pptx_chunking_preserves_slide_metadata(temp_dir):
    """Verify PPTX chunking preserves slide numbers."""
    pptx_path = os.path.join(temp_dir, "pitch.pptx")
    prs = pptx.Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "Universal AI RAG"
    prs.save(pptx_path)

    parsed_doc = ParserFactory.parse_file_sync(pptx_path)
    doc_id = uuid.uuid4()

    chunker_service = ChunkingService()
    chunks = chunker_service.chunk_document(parsed_doc, document_id=doc_id)

    assert len(chunks) == 1
    chunk = chunks[0]
    assert chunk.document_id == doc_id
    assert chunk.metadata["slide"] == 1
    assert "Universal AI RAG" in chunk.text


def test_json_chunking_preserves_record_metadata(temp_dir):
    """Verify JSON chunking preserves structured key paths."""
    json_path = os.path.join(temp_dir, "data.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"org": "OpenAI", "models": ["GPT-4o", "BGE-M3"]}, f)

    parsed_doc = ParserFactory.parse_file_sync(json_path)
    doc_id = uuid.uuid4()

    chunker_service = ChunkingService()
    chunks = chunker_service.chunk_document(parsed_doc, document_id=doc_id)

    assert len(chunks) > 0
    full_text = " ".join(c.text for c in chunks)
    assert "OpenAI" in full_text
    assert "models[0]: GPT-4o" in full_text


def test_configurable_chunk_size_and_overlap(temp_dir):
    """Verify recursive character splitting respects custom chunk_size and chunk_overlap."""
    txt_path = os.path.join(temp_dir, "long_text.txt")
    long_content = "Word " * 200  # 1000 characters
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(long_content)

    parsed_doc = ParserFactory.parse_file_sync(txt_path)

    # Test with small chunk size of 150 chars, overlap 30
    chunker_service = ChunkingService(default_chunk_size=150, default_chunk_overlap=30)
    chunks = chunker_service.chunk_document(parsed_doc, chunk_size=150, chunk_overlap=30)

    assert len(chunks) > 1
    for chunk in chunks:
        # Chunks should be within bounds
        assert len(chunk.text) <= 200


def test_chunk_json_serialization():
    """Verify Chunk object serializes to JSON matching the required schema."""
    c = Chunk(
        chunk_id=uuid.UUID("3fa85f64-5717-4562-b3fc-2c963f66afa6"),
        document_id=uuid.UUID("7ec7b6ea-decc-4951-bd12-f7dc83e0f5ea"),
        text="The quarterly sales exceeded target.",
        metadata={"page": 5, "sheet": "Sales"},
    )
    data = json.loads(c.model_dump_json())

    assert data["chunk_id"] == "3fa85f64-5717-4562-b3fc-2c963f66afa6"
    assert data["document_id"] == "7ec7b6ea-decc-4951-bd12-f7dc83e0f5ea"
    assert data["text"] == "The quarterly sales exceeded target."
    assert data["metadata"]["page"] == 5
    assert data["metadata"]["sheet"] == "Sales"
