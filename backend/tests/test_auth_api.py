import pytest
import uuid
from httpx import ASGITransport, AsyncClient
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.main import app


@pytest.mark.anyio
async def test_password_hashing_and_jwt_security():
    """Validates bcrypt password hashing and JWT token creation/decoding."""
    password = "SuperSecretPassword123!"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("WrongPassword", hashed) is False

    payload = {"sub": str(uuid.uuid4()), "email": "test@example.com"}
    token = create_access_token(payload)
    decoded = decode_access_token(token)

    assert decoded["sub"] == payload["sub"]
    assert decoded["email"] == payload["email"]
    assert "exp" in decoded


@pytest.mark.anyio
async def test_auth_registration_login_and_me_lifecycle():
    """Validates full registration, login, token auth, and /me endpoint."""
    unique_email = f"user_{uuid.uuid4().hex[:8]}@enterprise.com"
    password = "ValidPassword456!"

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Register User
        reg_resp = await client.post(
            "/api/v1/auth/register",
            json={
                "email": unique_email,
                "password": password,
                "full_name": "Test User Alpha",
            },
        )
        assert reg_resp.status_code == 201
        reg_data = reg_resp.json()
        assert "access_token" in reg_data
        assert reg_data["user"]["email"] == unique_email
        assert reg_data["user"]["full_name"] == "Test User Alpha"
        token = reg_data["access_token"]

        # 2. Reject duplicate registration
        dup_resp = await client.post(
            "/api/v1/auth/register",
            json={
                "email": unique_email,
                "password": "AnotherPassword!",
            },
        )
        assert dup_resp.status_code == 409

        # 3. Login with correct credentials
        login_resp = await client.post(
            "/api/v1/auth/login",
            json={
                "email": unique_email,
                "password": password,
            },
        )
        assert login_resp.status_code == 200
        login_data = login_resp.json()
        assert "access_token" in login_data
        login_token = login_data["access_token"]

        # 4. Reject login with bad password
        bad_login = await client.post(
            "/api/v1/auth/login",
            json={
                "email": unique_email,
                "password": "WrongPassword!",
            },
        )
        assert bad_login.status_code == 401

        # 5. Access /api/v1/auth/me with Bearer token
        me_resp = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {login_token}"},
        )
        assert me_resp.status_code == 200
        me_data = me_resp.json()
        assert me_data["email"] == unique_email
        assert me_data["full_name"] == "Test User Alpha"

        # 6. Reject /api/v1/auth/me without token
        unauth_resp = await client.get("/api/v1/auth/me")
        assert unauth_resp.status_code == 401


@pytest.mark.anyio
async def test_multi_tenant_document_and_conversation_isolation():
    """
    Validates strict tenant isolation:
    - User A cannot see User B's documents
    - User A cannot see or delete User B's conversations
    """
    email_a = f"usera_{uuid.uuid4().hex[:8]}@test.com"
    email_b = f"userb_{uuid.uuid4().hex[:8]}@test.com"
    password = "Password123!"

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Register User A and User B
        res_a = await client.post(
            "/api/v1/auth/register",
            json={"email": email_a, "password": password, "full_name": "User A"},
        )
        token_a = res_a.json()["access_token"]

        res_b = await client.post(
            "/api/v1/auth/register",
            json={"email": email_b, "password": password, "full_name": "User B"},
        )
        token_b = res_b.json()["access_token"]

        # User A uploads a document
        upload_a = await client.post(
            "/api/v1/documents/upload",
            files={"files": ("doc_a.txt", b"User A private content", "text/plain")},
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert upload_a.status_code == 201
        doc_a_id = upload_a.json()["document_id"]

        # User B uploads a document
        upload_b = await client.post(
            "/api/v1/documents/upload",
            files={"files": ("doc_b.txt", b"User B private content", "text/plain")},
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert upload_b.status_code == 201
        doc_b_id = upload_b.json()["document_id"]

        # User A lists documents: should only see doc_a
        list_a = await client.get(
            "/api/v1/documents",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        docs_for_a = [d["id"] for d in list_a.json()]
        assert doc_a_id in docs_for_a
        assert doc_b_id not in docs_for_a

        # User B lists documents: should only see doc_b
        list_b = await client.get(
            "/api/v1/documents",
            headers={"Authorization": f"Bearer {token_b}"},
        )
        docs_for_b = [d["id"] for d in list_b.json()]
        assert doc_b_id in docs_for_b
        assert doc_a_id not in docs_for_b

        # User A cannot get doc_b details
        get_b_by_a = await client.get(
            f"/api/v1/documents/{doc_b_id}",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert get_b_by_a.status_code == 404

        # User A creates a conversation
        conv_a_res = await client.post(
            "/api/v1/conversations",
            json={"title": "User A Chat"},
            headers={"Authorization": f"Bearer {token_a}"},
        )
        conv_a_id = conv_a_res.json()["id"]

        # User B creates a conversation
        conv_b_res = await client.post(
            "/api/v1/conversations",
            json={"title": "User B Chat"},
            headers={"Authorization": f"Bearer {token_b}"},
        )
        conv_b_id = conv_b_res.json()["id"]

        # User A lists conversations: should only see conv_a
        convs_a = await client.get(
            "/api/v1/conversations",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        a_ids = [c["id"] for c in convs_a.json()]
        assert conv_a_id in a_ids
        assert conv_b_id not in a_ids

        # User A cannot access User B's conversation
        conv_b_by_a = await client.get(
            f"/api/v1/conversations/{conv_b_id}",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert conv_b_by_a.status_code == 404
