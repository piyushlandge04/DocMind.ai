from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid
from pydantic import BaseModel, ConfigDict, Field
from app.models.document import DocumentStatus, FileType


class DocumentUploadResponse(BaseModel):
    """Single uploaded document response contract."""

    document_id: uuid.UUID
    filename: str
    file_type: str
    status: str = "uploaded"

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "document_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
                "filename": "sales.xlsx",
                "file_type": "xlsx",
                "status": "uploaded",
            }
        },
    )


class DocumentBatchUploadResponse(BaseModel):
    """Batch document upload response container."""

    total_uploaded: int
    documents: List[DocumentUploadResponse]


class DocumentProcessResponse(BaseModel):
    """Document ingestion processing response contract."""

    document_id: uuid.UUID
    filename: str
    file_type: str
    status: str
    total_chunks: int = 0
    page_count: Optional[int] = None
    error: Optional[str] = None

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "document_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
                "filename": "sales.xlsx",
                "file_type": "xlsx",
                "status": "completed",
                "total_chunks": 12,
                "page_count": 2,
                "error": None,
            }
        },
    )


class DocumentDetailResponse(BaseModel):
    """Comprehensive document details with metadata and chunk counts."""

    id: uuid.UUID
    user_id: uuid.UUID
    filename: str
    original_filename: str
    file_type: FileType
    mime_type: str
    file_size: int
    storage_path: str
    status: DocumentStatus
    page_count: Optional[int] = None
    file_metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
