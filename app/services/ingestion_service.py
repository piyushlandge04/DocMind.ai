import logging
import uuid
from typing import Optional
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import AppException, NotFoundException
from app.models.document import Document, DocumentChunk, DocumentStatus
from app.schemas.document import DocumentProcessResponse
from app.services.base import BaseService
from app.services.chunking.service import ChunkingService
from app.services.embedding_service import EmbeddingService
from app.services.parsers.factory import ParserFactory
from app.services.vector_store import VectorStoreService

logger = logging.getLogger("rag_chatbot.ingestion")


class IngestionService(BaseService):
    """
    Orchestrates the complete document ingestion pipeline:
    Document on Disk -> File Parser -> Normalization -> Chunking -> BGE-M3 Embeddings -> Qdrant -> PostgreSQL Sync.
    """

    def __init__(
        self,
        db: AsyncSession,
        chunking_service: Optional[ChunkingService] = None,
        embedding_service: Optional[EmbeddingService] = None,
        vector_store: Optional[VectorStoreService] = None,
    ):
        self.db = db
        self.chunking_service = chunking_service or ChunkingService()
        self.embedding_service = embedding_service or EmbeddingService.get_instance()
        self.vector_store = vector_store or VectorStoreService()

    async def process_document(self, document_id: uuid.UUID) -> DocumentProcessResponse:
        """
        Executes the end-to-end ingestion pipeline for a document record.

        Args:
            document_id: UUID of the document in PostgreSQL.

        Returns:
            DocumentProcessResponse with final processing state, chunks count, and errors (if any).
        """
        # 1. Fetch document from PostgreSQL
        result = await self.db.execute(select(Document).where(Document.id == document_id))
        doc = result.scalars().first()
        if not doc:
            raise NotFoundException(f"Document with ID '{document_id}' not found.")

        logger.info(f"Starting ingestion pipeline for document: '{doc.original_filename}' ({doc.id})")

        # 2. Update status to 'processing'
        doc.status = DocumentStatus.PROCESSING
        await self.db.commit()
        await self.db.refresh(doc)

        try:
            # 3. Parse File via ParserFactory
            file_type_str = doc.file_type.value if hasattr(doc.file_type, "value") else str(doc.file_type)
            parser = ParserFactory.get_parser(file_type_str)
            parsed_doc = await parser.parse(doc.storage_path)

            # Update document page/sheet counts and global metadata
            doc.page_count = parsed_doc.total_pages
            merged_metadata = dict(doc.file_metadata or {})
            merged_metadata.update(parsed_doc.metadata)
            doc.file_metadata = merged_metadata

            # 4. Chunk Document via ChunkingService
            chunks = self.chunking_service.chunk_document(
                parsed_doc=parsed_doc,
                document_id=doc.id,
            )

            if not chunks:
                raise AppException(f"No textual content could be extracted from document '{doc.original_filename}'.")

            # Attach user_id to chunk metadata for tenant isolation
            for chunk in chunks:
                chunk.metadata["user_id"] = str(doc.user_id)

            logger.info(f"Generated {len(chunks)} chunks for document '{doc.original_filename}'.")

            # 5. Generate BGE-M3 Embeddings
            logger.info(f"Generating 1024-d embeddings for {len(chunks)} chunks using BGE-M3...")
            embedded_items = await self.embedding_service.embed_chunk_objects_async(chunks)

            # 6. Upsert Vectors into Qdrant
            logger.info(f"Upserting {len(embedded_items)} vector points into Qdrant...")
            await self.vector_store.upsert_chunks(embedded_items)

            # 7. Persist relational chunks into PostgreSQL (Idempotent cleanup first)
            await self.db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == doc.id))

            for item in embedded_items:
                chunk_record = DocumentChunk(
                    document_id=doc.id,
                    chunk_index=item.get("metadata", {}).get("chunk_index", 0),
                    qdrant_point_id=uuid.UUID(item["chunk_id"]),
                    content=item["text"],
                    token_count=item.get("token_count", 0),
                    chunk_metadata=item["metadata"],
                )
                self.db.add(chunk_record)

            # 8. Update status to 'completed'
            doc.status = DocumentStatus.COMPLETED
            if "error" in doc.file_metadata:
                doc.file_metadata.pop("error", None)

            await self.db.commit()
            await self.db.refresh(doc)
            logger.info(f"Ingestion successfully completed for document '{doc.original_filename}' ({doc.id}).")

            return DocumentProcessResponse(
                document_id=doc.id,
                filename=doc.original_filename,
                file_type=file_type_str,
                status="completed",
                total_chunks=len(chunks),
                page_count=doc.page_count,
                error=None,
            )

        except Exception as exc:
            logger.error(f"Ingestion pipeline failed for document '{doc.original_filename}' ({doc.id}): {exc}", exc_info=True)
            doc.status = DocumentStatus.FAILED
            doc_meta = dict(doc.file_metadata or {})
            doc_meta["error"] = str(exc)
            doc.file_metadata = doc_meta
            await self.db.commit()
            await self.db.refresh(doc)

            return DocumentProcessResponse(
                document_id=doc.id,
                filename=doc.original_filename,
                file_type=file_type_str if "file_type_str" in locals() else "unknown",
                status="failed",
                total_chunks=0,
                page_count=doc.page_count,
                error=str(exc),
            )
