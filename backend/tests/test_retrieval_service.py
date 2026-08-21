import uuid
import pytest
from app.core.exceptions import BadRequestException
from app.services.embedding_service import EmbeddingService
from app.services.retrieval_service import RetrievalService
from app.services.vector_store import VectorStoreService


class MockEmbeddingService(EmbeddingService):
    def __init__(self):
        self.model_name = "mock-bge-m3"
        self.dimension = 1024
        self.device = "cpu"
        self.batch_size = 32
        self.normalize = True

    def embed_query(self, query: str):
        v = [0.0] * 1024
        if "revenue" in query.lower() or "sales" in query.lower():
            v[0] = 1.0
        else:
            v[1] = 1.0
        return v

    def embed_chunks(self, texts, batch_size=None):
        return [self.embed_query(t) for t in texts]


@pytest.mark.anyio
async def test_retrieval_pipeline():
    """
    Tests semantic retrieval flow:
    1. Upsert vector points to test collection
    2. Retrieve by query matching 'sales'
    3. Verify top_k, similarity scores, context construction, and source labels
    """
    test_collection = f"test_retrieval_{uuid.uuid4().hex[:8]}"
    mock_embeddings = MockEmbeddingService()
    vector_store = VectorStoreService()

    await vector_store.initialize(collection_name=test_collection)

    doc_id = str(uuid.uuid4())
    v_sales = [0.0] * 1024
    v_sales[0] = 1.0

    items = [
        {
            "chunk_id": str(uuid.uuid4()),
            "document_id": doc_id,
            "vector": v_sales,
            "text": "Total Q2 company sales reached $1.2M.",
            "metadata": {
                "filename": "q2_sales.xlsx",
                "file_type": "xlsx",
                "sheet": "Summary",
                "row": 12,
            },
        }
    ]
    await vector_store.upsert_chunks(items, collection_name=test_collection)

    retrieval_service = RetrievalService(
        embedding_service=mock_embeddings,
        vector_store=vector_store,
        default_top_k=3,
        default_threshold=0.3,
    )

    # Execute search
    result = await retrieval_service.retrieve(
        query="What were the total Q2 sales?",
        collection_name=test_collection,
    )

    assert result.total_retrieved == 1
    chunk = result.chunks[0]
    assert chunk.document_id == doc_id
    assert chunk.filename == "q2_sales.xlsx"
    assert chunk.sheet == "Summary"
    assert chunk.row == 12
    assert "q2_sales.xlsx | Sheet: Summary | Row 12" in chunk.citation_label
    assert "Total Q2 company sales reached $1.2M." in result.context_text

    # Cleanup test collection
    await vector_store.collections.delete_collection(test_collection)


@pytest.mark.anyio
async def test_retrieval_empty_query_raises_error():
    """Verify empty query string raises BadRequestException."""
    mock_embeddings = MockEmbeddingService()
    retrieval_service = RetrievalService(embedding_service=mock_embeddings)
    with pytest.raises(BadRequestException):
        await retrieval_service.retrieve("   ")
