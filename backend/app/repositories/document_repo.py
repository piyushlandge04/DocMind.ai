import uuid
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.document import Document, DocumentStatus, FileType
from app.repositories.base import BaseRepository


class DocumentRepository(BaseRepository[Document]):
    """Repository handling CRUD and specialized queries for Document entities."""

    def __init__(self, db: AsyncSession):
        super().__init__(model=Document, db=db)

    async def get_by_user(
        self,
        user_id: uuid.UUID,
        status: Optional[DocumentStatus] = None,
        file_type: Optional[FileType] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[Document]:
        """Fetches documents owned by a user with optional status and file type filters."""
        stmt = select(Document).where(Document.user_id == user_id)
        if status:
            stmt = stmt.where(Document.status == status)
        if file_type:
            stmt = stmt.where(Document.file_type == file_type)
        stmt = stmt.order_by(Document.created_at.desc()).offset(skip).limit(limit)

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_stored_filename(self, filename: str) -> Optional[Document]:
        """Fetches a document by its internal stored filename."""
        result = await self.db.execute(select(Document).where(Document.filename == filename))
        return result.scalars().first()
