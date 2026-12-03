import uuid
from typing import List, Optional, Union
from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_optional_current_user
from app.core.exceptions import NotFoundException
from app.db.session import get_db
from app.models.document import DocumentStatus, FileType
from app.models.user import User
from app.schemas.document import (
    DocumentDetailResponse,
    DocumentProcessResponse,
    DocumentUploadResponse,
)
from app.services.document_service import DocumentService
from app.services.ingestion_service import IngestionService

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post(
    "/upload",
    response_model=Union[DocumentUploadResponse, List[DocumentUploadResponse]],
    status_code=status.HTTP_201_CREATED,
    summary="Upload documents",
    description=(
        "Upload one or multiple files. Supported extensions: "
        ".pdf, .docx, .xlsx, .xls, .csv, .txt, .json, .md, .pptx."
    ),
)
async def upload_documents(
    files: List[UploadFile] = File(..., description="One or more files to upload"),
    current_user: User = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
) -> Union[DocumentUploadResponse, List[DocumentUploadResponse]]:
    """
    Handles single and batch file uploads:
    - Validates file extension and MIME types.
    - Validates file size against configured limit.
    - Stores raw binary safely on disk.
    - Inserts relational metadata in PostgreSQL partitioned by authenticated current_user.id.
    """
    service = DocumentService(db=db)
    results = await service.upload_multiple_documents(files=files, user_id=current_user.id)

    if len(results) == 1:
        return results[0]
    return results


@router.post(
    "/{document_id}/process",
    response_model=DocumentProcessResponse,
    status_code=status.HTTP_200_OK,
    summary="Process and vectorize document",
    description=(
        "Executes the full document ingestion pipeline: "
        "File Parsing -> Normalization -> Chunking -> BGE-M3 Embeddings -> Qdrant Upsert -> PostgreSQL Sync."
    ),
)
async def process_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> DocumentProcessResponse:
    """
    Triggers end-to-end document parsing, chunking, embedding generation,
    vector store indexing, and status updating.
    """
    ingestion_service = IngestionService(db=db)
    return await ingestion_service.process_document(document_id=document_id)


@router.get(
    "",
    response_model=List[DocumentDetailResponse],
    status_code=status.HTTP_200_OK,
    summary="List documents",
    description="Retrieve all documents owned by the authenticated user.",
)
async def list_documents(
    status: Optional[DocumentStatus] = Query(None, description="Filter by processing status"),
    file_type: Optional[FileType] = Query(None, description="Filter by file type"),
    skip: int = Query(0, ge=0, description="Offset"),
    limit: int = Query(50, ge=1, le=100, description="Limit"),
    current_user: User = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[DocumentDetailResponse]:
    """Lists documents with pagination and metadata for the current user."""
    service = DocumentService(db=db)
    documents = await service.document_repo.get_by_user(
        user_id=current_user.id,
        status=status,
        file_type=file_type,
        skip=skip,
        limit=limit,
    )
    return [DocumentDetailResponse.model_validate(doc) for doc in documents]


@router.get(
    "/{document_id}",
    response_model=DocumentDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get document details",
    description="Retrieve metadata and ingestion status for a specific document owned by user.",
)
async def get_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentDetailResponse:
    """Fetches a document record by ID ensuring user tenancy."""
    service = DocumentService(db=db)
    doc = await service.document_repo.get_by_id(document_id)
    if not doc or doc.user_id != current_user.id:
        raise NotFoundException(f"Document with ID '{document_id}' was not found.")
    return DocumentDetailResponse.model_validate(doc)


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete document",
    description="Deletes a document record from PostgreSQL and removes the stored physical file.",
)
async def delete_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Deletes a document from storage and database ensuring user tenancy."""
    service = DocumentService(db=db)
    doc = await service.document_repo.get_by_id(document_id)
    if not doc or doc.user_id != current_user.id:
        raise NotFoundException(f"Document with ID '{document_id}' was not found.")

    # Remove stored physical file
    service.storage_service.delete_file(doc.storage_path)

    # Remove vector embeddings from Qdrant
    try:
        from app.services.vector_store import VectorStoreService
        await VectorStoreService().delete_document_vectors(str(document_id))
    except Exception as exc:
        logger.warning(f"Could not purge Qdrant vectors for document '{document_id}': {exc}")

    # Delete relational record (cascades to document_chunks)
    await service.document_repo.delete(doc)
