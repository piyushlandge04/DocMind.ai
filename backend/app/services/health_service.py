from app.schemas.common import HealthResponse
from app.services.base import BaseService


class HealthService(BaseService):
    """Service handling application health check logic."""

    @staticmethod
    def check_health() -> HealthResponse:
        """Returns standard health status."""
        return HealthResponse(status="ok")
