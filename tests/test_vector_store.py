import uuid
import pytest
from app.services.vector_store import (
    CollectionManager,
    VectorDeleter,
    VectorSearcher,
    VectorStoreService,
    VectorUpserter,
    ping_qdrant,
)


@pytest.mark.anyio
async def test_qdrant_connectivity():
    """Verify live Qdrant container connection."""
    res = await ping_qdrant()
    assert res["status"] == "connected"
    assert "collections" in res


@pytest.mark.anyio
async def test_vector_store_end_to_end_lifecycle():
    """
    Tests complete vector store lifecycle:
    1. Collection initialization
    2. Batch upserting with required payload schema (page, sheet, row, slide)
    3. Similarity search
    4. Metadata filtered search
    5. Document vector deletion
    """
    test_collection = f"test_col_{uuid.uuid4().hex[:8]}"
    vector_service = VectorStoreService()

    # 1. Initialize Collection
    created = await vector_service.initialize(collection_name=test_collection)
    assert created is True

    # 2. Prepare Sample Embedded Chunks (1024-dim random unit vectors)
    doc_id_1 = str(uuid.uuid4())
    doc_id_2 = str(uuid.uuid4())

    # Create dummy 1024-dim vectors
    v1 = [0.0] * 1024
    v1[0] = 1.0  # Vector pointing to dimension 0 (Sales)

    v2 = [0.0] * 1024
    v2[1] = 1.0  # Vector pointing to dimension 1 (Engineering)

    v3 = [0.0] * 1024
    v3[0] = 0.9
    v3[2] = 0.1  # Vector similar to v1 (Q2 Revenue)

    embedded_items = [
        {
            "chunk_id": str(uuid.uuid4()),
            "document_id": doc_id_1,
            "vector": v1,
            "text": "[Sheet: Sales | Row: 1] Product: Laptop | Revenue: $50,000",
            "metadata": {
                "filename": "q2_sales.xlsx",
                "file_type": "xlsx",
                "sheet": "Sales",
                "row": 1,
            },
        },
        {
            "chunk_id": str(uuid.uuid4()),
            "document_id": doc_id_1,
            "vector": v3,
            "text": "[Page 2] Executive summary of Q2 financial revenue.",
            "metadata": {
                "filename": "q2_report.pdf",
                "file_type": "pdf",
                "page": 2,
            },
        },
        {
            "chunk_id": str(uuid.uuid4()),
            "document_id": doc_id_2,
            "vector": v2,
            "text": "[Slide 4] Engineering roadmap and microservices architecture.",
            "metadata": {
                "filename": "tech_deck.pptx",
                "file_type": "pptx",
                "slide": 4,
            },
        },
    ]

    # 3. Upsert Chunks
    upserted_count = await vector_service.upsert_chunks(
        embedded_items=embedded_items,
        collection_name=test_collection,
    )
    assert upserted_count == 3

    # 4. Search Vectors with Query Vector matching v1
    query_vector = v1
    results = await vector_service.search(
        query_vector=query_vector,
        limit=5,
        collection_name=test_collection,
    )

    assert len(results) >= 2
    top_hit = results[0]
    assert top_hit.document_id == doc_id_1
    assert top_hit.score > 0.95
    assert "Sales" in top_hit.text or "Revenue" in top_hit.text
    assert top_hit.sheet == "Sales" or top_hit.page == 2

    # 5. Filtered Search by Document ID
    doc2_results = await vector_service.search(
        query_vector=query_vector,
        limit=5,
        document_ids=[doc_id_2],
        collection_name=test_collection,
    )
    assert len(doc2_results) == 1
    assert doc2_results[0].document_id == doc_id_2
    assert doc2_results[0].slide == 4
    assert doc2_results[0].file_type == "pptx"

    # 6. Delete Document 1 Vectors
    await vector_service.delete_document_vectors(
        document_id=doc_id_1,
        collection_name=test_collection,
    )

    # Verify Document 1 vectors are gone
    remaining = await vector_service.search(
        query_vector=query_vector,
        limit=10,
        collection_name=test_collection,
    )
    assert len(remaining) == 1
    assert remaining[0].document_id == doc_id_2

    # Cleanup test collection
    await vector_service.collections.delete_collection(test_collection)
