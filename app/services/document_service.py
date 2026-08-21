import os
import uuid
from typing import List, Optional
from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.config.settings import settings
from app.core.exceptions import BadRequestException
from app.models.document import Document, DocumentStatus, FileType
from app.models.user import User
from app.repositories.document_repo import DocumentRepository
from app.schemas.document import DocumentUploadResponse
from app.services.base import BaseService
from app.services.storage_service import StorageService

EXTENSION_MAP = {
    "pdf": (FileType.PDF, "application/pdf"),
    "docx": (FileType.DOCX, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    "xlsx": (FileType.XLSX, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "xls": (FileType.XLS, "application/vnd.ms-excel"),
    "csv": (FileType.CSV, "text/csv"),
    "txt": (FileType.TXT, "text/plain"),
    "json": (FileType.JSON, "application/json"),
    "md": (FileType.MARKDOWN, "text/markdown"),
    "pptx": (FileType.PPTX, "application/vnd.openxmlformats-officedocument.presentationml.presentation"),
}


class DocumentService(BaseService):
    """Service handling document upload validations, file storage, and database persistence."""

    def __init__(self, db: AsyncSession, storage_service: Optional[StorageService] = None):
        self.db = db
        self.document_repo = DocumentRepository(db)
        self.storage_service = storage_service or StorageService()

    async def get_or_create_default_user(self, user_id: Optional[uuid.UUID] = None) -> User:
        """Retrieves user by ID or creates a system default user if none provided."""
        if user_id:
            result = await self.db.execute(select(User).where(User.id == user_id))
            user = result.scalars().first()
            if user:
                return user

        # Look up or create system demo user
        default_email = "default_user@ragchatbot.ai"
        result = await self.db.execute(select(User).where(User.email == default_email))
        user = result.scalars().first()
        if not user:
            user = User(
                email=default_email,
                hashed_password="default_system_password",
                full_name="Default System User",
            )
            self.db.add(user)
            await self.db.flush()
            await self.db.refresh(user)
        return user

    def validate_file_extension(self, filename: str) -> tuple[FileType, str]:
        """
        Extracts and validates file extension against supported formats.

        Returns:
            Tuple[FileType, default_mime_type]
        """
        if not filename or "." not in filename:
            raise BadRequestException("Invalid filename. File must have a valid extension.")

        ext = filename.rsplit(".", 1)[-1].lower()
        if ext not in settings.ALLOWED_EXTENSIONS or ext not in EXTENSION_MAP:
            allowed_list = ", ".join(f".{e}" for e in sorted(settings.ALLOWED_EXTENSIONS))
            raise BadRequestException(
                f"Unsupported file type '.{ext}'. Supported formats: {allowed_list}"
            )

        return EXTENSION_MAP[ext]

    async def upload_document(
        self,
        upload_file: UploadFile,
        user_id: Optional[uuid.UUID] = None,
    ) -> DocumentUploadResponse:
        """
        Validates, persists to disk, and records document metadata in PostgreSQL.
        """
        original_name = upload_file.filename or "uploaded_file"
        file_type, default_mime = self.validate_file_extension(original_name)

        # Detect MIME type (fallback to default standard MIME if missing)
        mime_type = upload_file.content_type or default_mime

        # 1. Resolve user
        user = await self.get_or_create_default_user(user_id)

        # 2. Save file safely to storage with collision prevention
        stored_filename, storage_path, file_size = await self.storage_service.save_upload_file(upload_file)

        # 3. Create document record in PostgreSQL
        try:
            document = Document(
                user_id=user.id,
                filename=stored_filename,
                original_filename=original_name,
                file_type=file_type,
                mime_type=mime_type,
                file_size=file_size,
                storage_path=storage_path,
                status=DocumentStatus.PENDING,
                file_metadata={},
            )
            self.db.add(document)
            await self.db.flush()
            await self.db.refresh(document)

            return DocumentUploadResponse(
                document_id=document.id,
                filename=document.original_filename,
                file_type=document.file_type.value,
                status="uploaded",
            )
        except Exception:
            # Clean up stored physical file if database transaction fails
            self.storage_service.delete_file(storage_path)
            raise

    async def upload_multiple_documents(
        self,
        files: List[UploadFile],
        user_id: Optional[uuid.UUID] = None,
    ) -> List[DocumentUploadResponse]:
        """
        Batch uploads multiple files with individual validation.
        """
        if not files:
            raise BadRequestException("No files were provided in the upload request.")

        results: List[DocumentUploadResponse] = []
        for file in files:
            upload_res = await self.upload_document(file, user_id=user_id)
            results.append(upload_res)

        return results
