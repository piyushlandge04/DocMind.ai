from typing import Any, Generic, List, Optional, Type, TypeVar
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """Generic async repository providing standard CRUD operations."""

    def __init__(self, model: Type[ModelType], db: AsyncSession):
        self.model = model
        self.db = db

    async def get_by_id(self, id: uuid.UUID) -> Optional[ModelType]:
        """Fetch single record by primary key UUID."""
        res = await self.db.execute(select(self.model).where(self.model.id == id))
        return res.scalars().first()

    async def list_all(self, limit: int = 100, offset: int = 0) -> List[ModelType]:
        """List records with pagination."""
        res = await self.db.execute(select(self.model).limit(limit).offset(offset))
        return list(res.scalars().all())

    async def create(self, instance: ModelType) -> ModelType:
        """Persist new model instance."""
        self.db.add(instance)
        await self.db.commit()
        await self.db.refresh(instance)
        return instance

    async def delete(self, instance: ModelType) -> None:
        """Remove record from database."""
        await self.db.delete(instance)
        await self.db.commit()
