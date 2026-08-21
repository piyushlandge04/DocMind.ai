import json
import os
import tempfile
import docx
import fitz  # PyMuPDF
import pandas as pd
import pptx
import pytest
from app.services.parsers.factory import ParserFactory
from app.services.parsers.pdf_parser import PDFParser
from app.services.parsers.docx_parser import DOCXParser
from app.services.parsers.excel_parser import ExcelParser
from app.services.parsers.csv_parser import CSVParser
from app.services.parsers.json_parser import JSONParser
from app.services.parsers.markdown_parser import MarkdownParser
from app.services.parsers.pptx_parser import PPTXParser
from app.services.parsers.txt_parser import TXTParser


@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


def test_pdf_parser(temp_dir):
    """Test PDF parser creates chunks with accurate page numbers."""
    pdf_path = os.path.join(temp_dir, "test.pdf")
    doc = fitz.open()

    # Page 1
    page1 = doc.new_page()
    page1.insert_text((50, 50), "First Page Content about AI.")
    # Page 2
    page2 = doc.new_page()
    page2.insert_text((50, 50), "Second Page Content with Financial Data.")
    doc.save(pdf_path)
    doc.close()

    parser = ParserFactory.get_parser("pdf")
    assert isinstance(parser, PDFParser)

    parsed = parser.parse_sync(pdf_path)
    assert parsed.file_type == "pdf"
    assert parsed.total_pages == 2
    assert len(parsed.chunks) == 2
    assert parsed.chunks[0].page_number == 1
    assert "First Page Content" in parsed.chunks[0].content
    assert parsed.chunks[1].page_number == 2
    assert "Second Page Content" in parsed.chunks[1].content


def test_docx_parser(temp_dir):
    """Test DOCX parser extracts paragraphs, headings, and markdown tables."""
    docx_path = os.path.join(temp_dir, "test.docx")
    doc = docx.Document()
    doc.add_heading("Project Overview", level=1)
    doc.add_paragraph("This is a detailed specification of the RAG Chatbot.")

    # Add a table
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Feature"
    table.cell(0, 1).text = "Status"
    table.cell(1, 0).text = "Vector Search"
    table.cell(1, 1).text = "Ready"
    doc.save(docx_path)

    parser = ParserFactory.get_parser("docx")
    assert isinstance(parser, DOCXParser)

    parsed = parser.parse_sync(docx_path)
    assert parsed.file_type == "docx"
    assert parsed.total_chunks >= 2
    assert any("Project Overview" in c.content for c in parsed.chunks)
    assert any("| Feature | Status |" in c.content for c in parsed.chunks)


def test_excel_parser(temp_dir):
    """Test Excel parser extracts multi-sheet names and row metadata."""
    xlsx_path = os.path.join(temp_dir, "test.xlsx")
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        df1 = pd.DataFrame({"Item": ["Widget A", "Widget B"], "Cost": [10.5, 20.0]})
        df1.to_excel(writer, sheet_name="Q1_Sales", index=False)

        df2 = pd.DataFrame({"Department": ["Engineering", "Sales"], "Headcount": [45, 20]})
        df2.to_excel(writer, sheet_name="Headcount", index=False)

    parser = ParserFactory.get_parser("xlsx")
    assert isinstance(parser, ExcelParser)

    parsed = parser.parse_sync(xlsx_path)
    assert parsed.file_type == "xlsx"
    assert parsed.metadata["sheet_names"] == ["Q1_Sales", "Headcount"]
    assert any("Sheet: Q1_Sales" in c.content for c in parsed.chunks)
    assert any("Widget A" in c.content for c in parsed.chunks)
    assert any("Engineering" in c.content for c in parsed.chunks)


def test_csv_parser(temp_dir):
    """Test CSV parser extracts headers and formats row lines."""
    csv_path = os.path.join(temp_dir, "test.csv")
    df = pd.DataFrame({"id": [1, 2], "city": ["Tokyo", "Berlin"], "pop": [14000000, 3700000]})
    df.to_csv(csv_path, index=False)

    parser = ParserFactory.get_parser("csv")
    assert isinstance(parser, CSVParser)

    parsed = parser.parse_sync(csv_path)
    assert parsed.file_type == "csv"
    assert parsed.metadata["total_rows"] == 2
    assert "CSV Schema: id, city, pop" in parsed.chunks[0].content
    assert "city: Tokyo" in parsed.chunks[0].content


def test_json_parser(temp_dir):
    """Test JSON parser flattens nested dicts into searchable dot notation."""
    json_path = os.path.join(temp_dir, "test.json")
    data = {
        "company": "Tech Corp",
        "departments": [
            {"name": "AI Labs", "budget": 5000000},
            {"name": "Infrastructure", "budget": 2000000},
        ],
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f)

    parser = ParserFactory.get_parser("json")
    assert isinstance(parser, JSONParser)

    parsed = parser.parse_sync(json_path)
    assert parsed.file_type == "json"
    assert parsed.total_chunks > 0
    full_text = parsed.full_text
    assert "Tech Corp" in full_text
    assert "departments[0].name: AI Labs" in full_text
    assert "departments[1].budget: 2000000" in full_text


def test_pptx_parser(temp_dir):
    """Test PPTX parser extracts slide text, titles, and preserves slide numbers."""
    pptx_path = os.path.join(temp_dir, "test.pptx")
    prs = pptx.Presentation()
    slide_layout = prs.slide_layouts[0]  # Title slide
    slide = prs.slides.add_slide(slide_layout)
    slide.shapes.title.text = "Q3 Product Strategy"
    slide.placeholders[1].text = "1. AI Search\n2. Real-time RAG"
    prs.save(pptx_path)

    parser = ParserFactory.get_parser("pptx")
    assert isinstance(parser, PPTXParser)

    parsed = parser.parse_sync(pptx_path)
    assert parsed.file_type == "pptx"
    assert parsed.total_pages == 1
    assert parsed.chunks[0].page_number == 1
    assert "Q3 Product Strategy" in parsed.chunks[0].content
    assert "AI Search" in parsed.chunks[0].content


def test_markdown_parser(temp_dir):
    """Test Markdown parser splits on headers and retains section names."""
    md_path = os.path.join(temp_dir, "test.md")
    content = "# Architecture\nOverview of the system.\n\n## Database\nPostgreSQL is used."
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(content)

    parser = ParserFactory.get_parser("md")
    assert isinstance(parser, MarkdownParser)

    parsed = parser.parse_sync(md_path)
    assert parsed.file_type == "md"
    assert len(parsed.chunks) == 2
    assert parsed.chunks[0].section_header == "Architecture"
    assert "Overview of the system" in parsed.chunks[0].content
    assert parsed.chunks[1].section_header == "Database"
    assert "PostgreSQL is used" in parsed.chunks[1].content


def test_txt_parser(temp_dir):
    """Test plain text parser splits on double newlines."""
    txt_path = os.path.join(temp_dir, "test.txt")
    content = "Paragraph 1 with intro.\n\nParagraph 2 with details."
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(content)

    parser = ParserFactory.get_parser("txt")
    assert isinstance(parser, TXTParser)

    parsed = parser.parse_sync(txt_path)
    assert parsed.file_type == "txt"
    assert len(parsed.chunks) == 2
    assert parsed.chunks[0].content == "Paragraph 1 with intro."
    assert parsed.chunks[1].content == "Paragraph 2 with details."


@pytest.mark.anyio
async def test_parser_factory_async_execution(temp_dir):
    """Test ParserFactory async execution method."""
    txt_path = os.path.join(temp_dir, "async_test.txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("Async parser content.")

    parsed = await ParserFactory.parse_file_async(txt_path)
    assert parsed.file_type == "txt"
    assert "Async parser content" in parsed.chunks[0].content
