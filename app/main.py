from contextlib import asynccontextmanager
from typing import AsyncGenerator
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.router import api_v1_router
from app.config.settings import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import logger, setup_logging
from app.schemas.common import HealthResponse


from app.db.base import Base
from app.db.database import engine
import app.models  # noqa: F401

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan events (startup and shutdown)."""
    # Startup
    setup_logging()
    logger.info(f"Starting {settings.APP_NAME} in [{settings.APP_ENV}] mode...")
    logger.info(f"CORS origins allowed: {settings.ALLOWED_ORIGINS}")

    # Auto-initialize database tables
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables initialized.")
    except Exception as exc:
        logger.warning(f"Database table initialization warning: {exc}")

    # Auto-ensure Qdrant collection exists
    try:
        from app.services.vector_store.collection import CollectionManager
        mgr = CollectionManager()
        await mgr.ensure_collection()
        logger.info("Qdrant vector collection verified.")
    except Exception as exc:
        logger.warning(f"Qdrant vector collection init warning: {exc}")

    # Warm up embedding model in worker thread
    try:
        from app.services.embedding_service import EmbeddingService
        import asyncio
        asyncio.create_task(asyncio.to_thread(EmbeddingService.get_instance))
        logger.info("Embedding service warmup scheduled.")
    except Exception as exc:
        logger.warning(f"Embedding warmup warning: {exc}")

    yield
    # Shutdown
    logger.info(f"Shutting down {settings.APP_NAME}...")


def create_application() -> FastAPI:
    """FastAPI application factory."""
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        description="DocMind.AI — Production-Ready AI Document Intelligence API",
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        openapi_url="/openapi.json" if settings.DEBUG else None,
        lifespan=lifespan,
    )

    # 1. Configure CORS Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 2. Register Global Domain Exception Handlers
    register_exception_handlers(app)

    # 3. Root Health Check Endpoint (Exact match for GET /health)
    @app.get(
        "/health",
        response_model=HealthResponse,
        status_code=status.HTTP_200_OK,
        tags=["Health"],
        summary="Application health check",
    )
    async def root_health() -> HealthResponse:
        return HealthResponse(status="ok")

    # 4. Mount Versioned API Routers
    app.include_router(api_v1_router, prefix=settings.API_V1_STR)

    return app


app = create_application()
