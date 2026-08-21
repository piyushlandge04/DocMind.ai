import io
import os
import uuid
import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app


@pytest.mark.anyio
async def test_single_document_upload():
    """Test uploading a single valid XLSX file."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        file_content = b"Item,Price\nLaptop,1200\nMouse,25"
        files = [
            ("files", ("sales.xlsx", io.BytesIO(file_content), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"))
        ]

        response = await client.post("/api/v1/documents/upload", files=files)
        assert response.status_code == 201
        data = response.json()

        assert "document_id" in data
        assert data["filename"] == "sales.xlsx"
        assert data["file_type"] == "xlsx"
        assert data["status"] == "uploaded"


@pytest.mark.anyio
async def test_multi_document_batch_upload_all_formats():
    """Test uploading all 9 supported document types in a single request."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        test_files = [
            ("files", ("report.pdf", io.BytesIO(b"%PDF-1.4 sample pdf content"), "application/pdf")),
            ("files", ("spec.docx", io.BytesIO(b"PK sample docx content"), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
            ("files", ("data.csv", io.BytesIO(b"id,name\n1,Alpha\n2,Beta"), "text/csv")),
            ("files", ("legacy.xls", io.BytesIO(b"D0CF11E0 sample xls"), "application/vnd.ms-excel")),
            ("files", ("slides.pptx", io.BytesIO(b"PK sample pptx content"), "application/vnd.openxmlformats-officedocument.presentationml.presentation")),
            ("files", ("guide.md", io.BytesIO(b"# Markdown Guide\nSome text"), "text/markdown")),
            ("files", ("config.json", io.BytesIO(b'{"setting": true}'), "application/json")),
            ("files", ("notes.txt", io.BytesIO(b"Plain text notes"), "text/plain")),
        ]

        response = await client.post("/api/v1/documents/upload", files=test_files)
        assert response.status_code == 201
        data = response.json()

        assert isinstance(data, list)
        assert len(data) == 8

        expected_types = {"pdf", "docx", "csv", "xls", "pptx", "md", "json", "txt"}
        uploaded_types = {item["file_type"] for item in data}
        assert expected_types.issubset(uploaded_types)

        for item in data:
            assert "document_id" in item
            assert item["status"] == "uploaded"


@pytest.mark.anyio
async def test_reject_unsupported_file_extension():
    """Test that unsupported file extensions are rejected with 400 Bad Request."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        files = [
            ("files", ("malware.exe", io.BytesIO(b"MZ executable content"), "application/x-msdownload"))
        ]

        response = await client.post("/api/v1/documents/upload", files=files)
        assert response.status_code == 400
        error = response.json()
        assert "Unsupported file type '.exe'" in error["error"]["message"]


@pytest.mark.anyio
async def test_reject_empty_file():
    """Test that empty 0-byte files are rejected."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        files = [
            ("files", ("empty.pdf", io.BytesIO(b""), "application/pdf"))
        ]

        response = await client.post("/api/v1/documents/upload", files=files)
        assert response.status_code == 400
        error = response.json()
        assert "empty (0 bytes)" in error["error"]["message"]


@pytest.mark.anyio
async def test_document_details_and_deletion_lifecycle():
    """Test full document lifecycle: Upload -> Get Details -> Delete."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Upload
        files = [
            ("files", ("test_lifecycle.pdf", io.BytesIO(b"%PDF-1.4 content"), "application/pdf"))
        ]
        upload_resp = await client.post("/api/v1/documents/upload", files=files)
        assert upload_resp.status_code == 201
        doc_id = upload_resp.json()["document_id"]

        # 2. Get Document by ID
        get_resp = await client.get(f"/api/v1/documents/{doc_id}")
        assert get_resp.status_code == 200
        doc_data = get_resp.json()
        assert doc_data["id"] == doc_id
        assert doc_data["original_filename"] == "test_lifecycle.pdf"
        assert os.path.exists(doc_data["storage_path"])

        # 3. Delete Document
        del_resp = await client.delete(f"/api/v1/documents/{doc_id}")
        assert del_resp.status_code == 204

        # 4. Verify Document is gone from DB and filesystem
        get_again = await client.get(f"/api/v1/documents/{doc_id}")
        assert get_again.status_code == 404
        assert not os.path.exists(doc_data["storage_path"])
