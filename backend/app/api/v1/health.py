from fastapi import APIRouter, status
from app.schemas.common import HealthResponse
from app.services.health_service import HealthService

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Health check endpoint",
    description="Returns current health status of the application.",
)
async def get_health() -> HealthResponse:
    """Performs application health check."""
    return HealthService.check_health()
