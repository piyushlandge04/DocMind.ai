import math
import uuid
import numpy as np
import pytest
from app.core.exceptions import BadRequestException
from app.services.chunking.base import Chunk
from app.services.embedding_service import EmbeddingService


@pytest.fixture(scope="module")
def embedding_service():
    """Module-scoped embedding service instance (loaded once)."""
    return EmbeddingService.get_instance()


def test_singleton_pattern():
    """Verify that get_instance returns the exact same object reference."""
    instance1 = EmbeddingService.get_instance()
    instance2 = EmbeddingService.get_instance()
    assert instance1 is instance2
    assert instance1.model is instance2.model


def test_embed_query_dimension_and_normalization(embedding_service):
    """Verify query embedding produces 1024-d unit vector for BGE-M3."""
    query = "What were the quarterly revenue results?"
    vector = embedding_service.embed_query(query)

    assert isinstance(vector, list)
    assert len(vector) == 1024
    assert all(isinstance(val, float) for val in vector)

    # Check L2 unit normalization (norm should be ~1.0)
    norm = np.linalg.norm(np.array(vector))
    assert math.isclose(norm, 1.0, rel_tol=1e-3)


def test_embed_chunks_batching(embedding_service):
    """Verify batch embedding produces correct number of vectors matching chunk count."""
    chunks = [
        "First chunk discussing software engineering practices.",
        "Second chunk covering quarterly sales and profit margins.",
        "Third chunk outlining employee benefits and leave policies.",
    ]

    vectors = embedding_service.embed_chunks(chunks, batch_size=2)
    assert len(vectors) == 3
    for v in vectors:
        assert len(v) == 1024
        norm = np.linalg.norm(np.array(v))
        assert math.isclose(norm, 1.0, rel_tol=1e-3)


@pytest.mark.anyio
async def test_embed_chunk_objects_async(embedding_service):
    """Verify async chunk object embedding pipeline."""
    doc_id = uuid.uuid4()
    chunk_list = [
        Chunk(
            chunk_id=uuid.uuid4(),
            document_id=doc_id,
            text="AI and RAG systems are transforming information retrieval.",
            metadata={"page": 1, "filename": "ai_overview.pdf"},
        ),
        Chunk(
            chunk_id=uuid.uuid4(),
            document_id=doc_id,
            text="Vector databases enable sub-second nearest neighbor search.",
            metadata={"page": 2, "filename": "ai_overview.pdf"},
        ),
    ]

    results = await embedding_service.embed_chunk_objects_async(chunk_list)
    assert len(results) == 2

    for item in results:
        assert "chunk_id" in item
        assert "document_id" in item
        assert item["document_id"] == str(doc_id)
        assert len(item["vector"]) == 1024
        assert "metadata" in item


def test_semantic_similarity_ranking(embedding_service):
    """Verify that semantically related texts have higher cosine similarity than unrelated texts."""
    q_vec = np.array(embedding_service.embed_query("annual sales and revenue"))
    related_vec = np.array(embedding_service.embed_query("yearly financial earnings and income statement"))
    unrelated_vec = np.array(embedding_service.embed_query("cellular mitosis and DNA replication in biology"))

    # Cosine similarity between unit normalized vectors is dot product
    sim_related = np.dot(q_vec, related_vec)
    sim_unrelated = np.dot(q_vec, unrelated_vec)

    assert sim_related > sim_unrelated
    assert sim_related > 0.6  # High semantic correlation


def test_empty_query_validation(embedding_service):
    """Verify empty query raises BadRequestException."""
    with pytest.raises(BadRequestException):
        embedding_service.embed_query("   ")
