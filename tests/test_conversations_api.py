import pytest
from httpx import AsyncClient


@pytest.mark.anyio
async def test_conversation_lifecycle(client: AsyncClient, auth_headers: dict):
    """Tests complete Conversation API lifecycle in database."""
    # 1. Create a conversation
    create_res = await client.post(
        "/api/v1/conversations",
        json={"title": "Q3 Financial Analysis"},
        headers=auth_headers,
    )
    assert create_res.status_code == 201
    data = create_res.json()
    assert "id" in data
    assert data["title"] == "Q3 Financial Analysis"
    conv_id = data["id"]

    # 2. List conversations
    list_res = await client.get("/api/v1/conversations", headers=auth_headers)
    assert list_res.status_code == 200
    threads = list_res.json()
    assert any(t["id"] == conv_id for t in threads)

    # 3. Get single conversation details
    detail_res = await client.get(f"/api/v1/conversations/{conv_id}", headers=auth_headers)
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["id"] == conv_id
    assert detail["title"] == "Q3 Financial Analysis"
    assert isinstance(detail["messages"], list)

    # 4. Rename conversation
    rename_res = await client.patch(
        f"/api/v1/conversations/{conv_id}",
        json={"title": "Renamed Q3 Discussion"},
        headers=auth_headers,
    )
    assert rename_res.status_code == 200
    assert rename_res.json()["title"] == "Renamed Q3 Discussion"

    # 5. Delete conversation
    del_res = await client.delete(f"/api/v1/conversations/{conv_id}", headers=auth_headers)
    assert del_res.status_code == 204

    # 6. Verify 404 after deletion
    verify_res = await client.get(f"/api/v1/conversations/{conv_id}", headers=auth_headers)
    assert verify_res.status_code == 404
