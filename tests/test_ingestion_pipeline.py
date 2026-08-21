import io
import json
import uuid
import fitz
import pandas as pd
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.document import Document, DocumentChunk, DocumentStatus
from app.services.embedding_service import EmbeddingService


class MockEmbeddingService(EmbeddingService):
    """Fast deterministic embedding service mock for unit and integration tests."""

    def __init__(self):
        self.model_name = "mock-bge-m3"
        self.dimension = 1024
        self.device = "cpu"
        self.batch_size = 32
        self.normalize = True

    def embed_query(self, query: str):
        val = (hash(query) % 1000) / 1000.0
        v = [0.0] * 1024
        v[0] = val
        v[1] = 1.0 - abs(val)
        return v

    def embed_chunks(self, texts, batch_size=None):
        return [self.embed_query(t) for t in texts]


@pytest.fixture
def mock_embeddings(monkeypatch):
    """Overrides EmbeddingService singleton with fast MockEmbeddingService."""
    mock_instance = MockEmbeddingService()
    monkeypatch.setattr(EmbeddingService, "get_instance", lambda: mock_instance)
    return mock_instance


@pytest.mark.anyio
async def test_pdf_ingestion_pipeline_end_to_end(
    client: AsyncClient,
    auth_headers: dict,
    db_session: AsyncSession,
    mock_embeddings,
):
    """
    Test complete PDF ingestion lifecycle:
    Upload -> POST /process -> Parsing -> Chunking -> Embeddings -> Qdrant -> Database Chunks & Completed Status.
    """
    # 1. Create a 2-page sample PDF
    pdf_stream = io.BytesIO()
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text((50, 50), "PDF Section 1: Introduction to Universal AI RAG architecture.")
    p2 = doc.new_page()
    p2.insert_text((50, 50), "PDF Section 2: PostgreSQL and Qdrant integration details.")
    doc.save(pdf_stream)
    doc.close()
    pdf_stream.seek(0)

    # 2. Upload file
    upload_resp = await client.post(
        "/api/v1/documents/upload",
        files={"files": ("rag_paper.pdf", pdf_stream.getvalue(), "application/pdf")},
        headers=auth_headers,
    )
    assert upload_resp.status_code == 201
    doc_id = upload_resp.json()["document_id"]

    # 3. Process document
    process_resp = await client.post(f"/api/v1/documents/{doc_id}/process", headers=auth_headers)
    assert process_resp.status_code == 200
    data = process_resp.json()
    assert data["document_id"] == doc_id
    assert data["status"] == "completed"
    assert data["total_chunks"] == 2
    assert data["page_count"] == 2
    assert data["error"] is None

    # 4. Verify Document state
    res = await db_session.execute(select(Document).where(Document.id == uuid.UUID(doc_id)))
    db_doc = res.scalars().first()
    assert db_doc is not None
    assert db_doc.status == DocumentStatus.COMPLETED
    assert db_doc.page_count == 2

    # 5. Verify DocumentChunks
    chunk_res = await db_session.execute(
        select(DocumentChunk).where(DocumentChunk.document_id == uuid.UUID(doc_id))
    )
    chunks = chunk_res.scalars().all()
    assert len(chunks) == 2
    assert chunks[0].chunk_metadata["page"] == 1
    assert chunks[1].chunk_metadata["page"] == 2


@pytest.mark.anyio
async def test_excel_ingestion_pipeline_end_to_end(
    client: AsyncClient,
    auth_headers: dict,
    db_session: AsyncSession,
    mock_embeddings,
):
    """
    Test complete Excel ingestion lifecycle:
    Upload -> POST /process -> Chunking with Sheet & Row metadata -> Qdrant & DB.
    """
    # Create Excel file
    excel_stream = io.BytesIO()
    with pd.ExcelWriter(excel_stream, engine="openpyxl") as writer:
        df = pd.DataFrame({
            "Region": ["North America", "Europe", "Asia"],
            "Q1_Revenue": [500000, 420000, 610000],
            "Growth": ["12%", "8%", "21%"],
        })
        df.to_excel(writer, sheet_name="Financials", index=False)
    excel_stream.seek(0)

    # Upload
    upload_resp = await client.post(
        "/api/v1/documents/upload",
        files={"files": ("financials_2026.xlsx", excel_stream.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers=auth_headers,
    )
    assert upload_resp.status_code == 201
    doc_id = upload_resp.json()["document_id"]

    # Process
    process_resp = await client.post(f"/api/v1/documents/{doc_id}/process", headers=auth_headers)
    assert process_resp.status_code == 200
    data = process_resp.json()
    assert data["status"] == "completed"
    assert data["total_chunks"] >= 1

    # Verify DB chunks have sheet metadata
    chunk_res = await db_session.execute(
        select(DocumentChunk).where(DocumentChunk.document_id == uuid.UUID(doc_id))
    )
    chunks = chunk_res.scalars().all()
    assert len(chunks) >= 1
    assert chunks[0].chunk_metadata["sheet"] == "Financials"


@pytest.mark.anyio
async def test_json_and_csv_ingestion_pipeline(
    client: AsyncClient,
    auth_headers: dict,
    mock_embeddings,
):
    """Test JSON and CSV document ingestion pipelines."""
    # 1. JSON
    json_content = json.dumps({"project": "RAG Chatbot", "stack": ["FastAPI", "PostgreSQL", "Qdrant"]})
    upload_resp = await client.post(
        "/api/v1/documents/upload",
        files={"files": ("config.json", json_content.encode("utf-8"), "application/json")},
        headers=auth_headers,
    )
    json_doc_id = upload_resp.json()["document_id"]
    process_resp = await client.post(f"/api/v1/documents/{json_doc_id}/process", headers=auth_headers)
    assert process_resp.status_code == 200
    assert process_resp.json()["status"] == "completed"

    # 2. CSV
    csv_content = "id,name,role\n1,Alice,Engineer\n2,Bob,Architect"
    csv_resp = await client.post(
        "/api/v1/documents/upload",
        files={"files": ("team.csv", csv_content.encode("utf-8"), "text/csv")},
        headers=auth_headers,
    )
    csv_doc_id = csv_resp.json()["document_id"]
    csv_process_resp = await client.post(f"/api/v1/documents/{csv_doc_id}/process", headers=auth_headers)
    assert csv_process_resp.status_code == 200
    assert csv_process_resp.json()["status"] == "completed"


@pytest.mark.anyio
async def test_nonexistent_document_process_returns_404(client: AsyncClient, auth_headers: dict):
    """Verify processing non-existent document ID returns 404."""
    random_id = uuid.uuid4()
    resp = await client.post(f"/api/v1/documents/{random_id}/process", headers=auth_headers)
    assert resp.status_code == 404
