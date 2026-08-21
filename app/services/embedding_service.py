import asyncio
import logging
import os
import threading
from typing import Any, Dict, List, Optional
import numpy as np

# Optimize CPU inference threads and disable tokenizer parallelism deadlocks
os.environ["TOKENIZERS_PARALLELISM"] = "false"
try:
    import torch
    torch.set_num_threads(min(4, os.cpu_count() or 4))
except Exception:
    pass

from sentence_transformers import SentenceTransformer
from app.config.settings import settings
from app.core.exceptions import AppException, BadRequestException
from app.services.base import BaseService
from app.services.chunking.base import Chunk

logger = logging.getLogger("rag_chatbot.embeddings")


class EmbeddingService(BaseService):
    """
    Production-ready Embedding Service for BAAI/bge-m3.

    Design Features:
    - Thread-safe Singleton: Model weights are loaded into memory exactly once.
    - Configurable: Model identifier, device (CPU/CUDA/MPS), batch size, and L2 normalization.
    - High-throughput Batching: Encodes document chunks in configurable sub-batches.
    - Non-blocking Async Interface: Offloads heavy matrix operations to worker threads via asyncio.to_thread.
    """

    _instance: Optional["EmbeddingService"] = None
    _model: Optional[SentenceTransformer] = None
    _lock = threading.RLock()

    def __init__(
        self,
        model_name: str = settings.EMBEDDING_MODEL,
        device: Optional[str] = None,
        batch_size: int = settings.EMBEDDING_BATCH_SIZE,
        normalize: bool = settings.EMBEDDING_NORMALIZE,
    ):
        self.model_name = model_name
        self.device = device or self._detect_optimal_device()
        self.batch_size = batch_size
        self.normalize = normalize
        self.dimension = settings.EMBEDDING_DIMENSION

        # Ensure model is initialized once
        self._ensure_model_loaded()

    @classmethod
    def get_instance(cls) -> "EmbeddingService":
        """Thread-safe singleton accessor."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def _detect_optimal_device(self) -> str:
        """Determines best compute device based on settings and available hardware."""
        configured = settings.EMBEDDING_DEVICE.lower()
        if configured != "auto":
            return configured

        try:
            import torch

            if torch.cuda.is_available():
                return "cuda"
        except Exception:
            pass
        return "cpu"

    def _ensure_model_loaded(self) -> None:
        """Loads SentenceTransformer model weights once into memory with thread safety."""
        if EmbeddingService._model is None:
            with EmbeddingService._lock:
                if EmbeddingService._model is None:
                    try:
                        logger.info(f"Loading embedding model '{self.model_name}' on device '{self.device}'...")
                        EmbeddingService._model = SentenceTransformer(
                            model_name_or_path=self.model_name,
                            device=self.device,
                        )
                        logger.info(f"Successfully loaded '{self.model_name}' (dimension={self.dimension}).")
                    except Exception as exc:
                        logger.error(f"Failed to load embedding model '{self.model_name}': {exc}", exc_info=True)
                        raise AppException(
                            f"Could not load AI embedding model '{self.model_name}': {str(exc)}"
                        )

    @property
    def model(self) -> SentenceTransformer:
        """Returns active model instance."""
        if EmbeddingService._model is None:
            self._ensure_model_loaded()
        return EmbeddingService._model  # type: ignore[return-value]

    def embed_query(self, query: str) -> List[float]:
        """
        Synchronously generates dense vector embedding for a user query.

        Args:
            query: User's query string.

        Returns:
            List[float]: 1024-dimensional normalized vector.
        """
        if not query or not query.strip():
            raise BadRequestException("Query text cannot be empty for embedding generation.")

        try:
            vector = self.model.encode(
                query.strip(),
                normalize_embeddings=self.normalize,
                show_progress_bar=False,
                convert_to_numpy=True,
            )
            return vector.tolist()
        except Exception as exc:
            logger.error(f"Error generating query embedding: {exc}", exc_info=True)
            raise AppException(f"Embedding generation failed: {str(exc)}")

    async def embed_query_async(self, query: str) -> List[float]:
        """Asynchronously generates dense vector embedding without blocking FastAPI event loop."""
        return await asyncio.to_thread(self.embed_query, query)

    def embed_chunks(
        self,
        texts: List[str],
        batch_size: Optional[int] = None,
    ) -> List[List[float]]:
        """
        Synchronously generates dense embeddings for a batch of text chunks.

        Args:
            texts: List of text chunk strings.
            batch_size: Optional batch size override (defaults to settings.EMBEDDING_BATCH_SIZE).

        Returns:
            List[List[float]]: List of 1024-dimensional normalized vectors.
        """
        if not texts:
            return []

        # Filter and sanitize
        clean_texts = [t.strip() if t.strip() else " " for t in texts]
        bs = batch_size or self.batch_size

        try:
            vectors: np.ndarray = self.model.encode(
                clean_texts,
                batch_size=bs,
                normalize_embeddings=self.normalize,
                show_progress_bar=False,
                convert_to_numpy=True,
            )
            return vectors.tolist()
        except Exception as exc:
            logger.error(f"Error generating chunk batch embeddings: {exc}", exc_info=True)
            raise AppException(f"Batch embedding generation failed: {str(exc)}")

    async def embed_chunks_async(
        self,
        texts: List[str],
        batch_size: Optional[int] = None,
    ) -> List[List[float]]:
        """Asynchronously generates batch dense embeddings without blocking event loop."""
        return await asyncio.to_thread(self.embed_chunks, texts, batch_size)

    async def embed_chunk_objects_async(
        self,
        chunks: List[Chunk],
        batch_size: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Embeds a list of Chunk objects and returns a list of dictionaries pairing
        each chunk with its dense vector, ready for Qdrant upsert and PostgreSQL sync.
        """
        if not chunks:
            return []

        texts = [chunk.text for chunk in chunks]
        vectors = await self.embed_chunks_async(texts, batch_size=batch_size)

        results = []
        for chunk, vector in zip(chunks, vectors):
            results.append({
                "chunk_id": str(chunk.chunk_id),
                "document_id": str(chunk.document_id) if chunk.document_id else None,
                "vector": vector,
                "text": chunk.text,
                "metadata": chunk.metadata,
                "token_count": chunk.token_count,
            })
        return results
