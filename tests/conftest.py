import os
import uuid
import pytest
from typing import AsyncGenerator
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from qdrant_client import AsyncQdrantClient

# Force test configuration
os.environ["APP_ENV"] = "test"
os.environ["OPENAI_API_KEY"] = "test-mock-key"
os.environ["SECRET_KEY"] = "test-secret-key-min-32-chars-long-test"

from app.main import app
from app.db.base import Base
from app.db.session import get_db
from app.models.user import User
from app.core.security import hash_password, create_access_token
import app.services.vector_store.qdrant_client as qc_mod

# Async SQLite engine for in-memory unit tests
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
test_session_factory = async_sessionmaker(
    bind=test_engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
    class_=AsyncSession,
)


@pytest.fixture(scope="session", autouse=True)
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
async def init_test_database():
    """Initializes schema before every test and cleans up afterwards."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture(autouse=True)
def mock_qdrant_in_memory(monkeypatch):
    """Provides an isolated, in-memory AsyncQdrantClient for all tests without external network dependencies."""
    mem_qdrant = AsyncQdrantClient(location=":memory:")
    monkeypatch.setattr(qc_mod, "get_async_qdrant_client", lambda: mem_qdrant)
    monkeypatch.setattr(qc_mod, "_async_client", mem_qdrant)

    async def mock_ping():
        cols = await mem_qdrant.get_collections()
        return {
            "status": "connected",
            "host": "localhost",
            "port": 6333,
            "collections_count": len(cols.collections),
            "collections": [c.name for c in cols.collections],
        }

    monkeypatch.setattr(qc_mod, "ping_qdrant", mock_ping)
    return mem_qdrant


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Yields an isolated test database session."""
    async with test_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """FastAPI async test client with database dependency override."""
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(db_session: AsyncSession) -> User:
    """Creates a sample test user for authenticated API test flows."""
    user = User(
        id=uuid.uuid4(),
        email=f"test_{uuid.uuid4().hex[:6]}@universal-rag.test",
        hashed_password=hash_password("ValidTestPass123!"),
        full_name="Unit Test User",
        is_active=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
async def auth_headers(test_user: User) -> dict:
    """Generates valid JWT Authorization header for test user."""
    token = create_access_token({"sub": str(test_user.id), "email": test_user.email})
    return {"Authorization": f"Bearer {token}"}
