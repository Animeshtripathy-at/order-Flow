"""Health check endpoints for application and MySQL database connectivity."""

from fastapi import APIRouter, status

from app.core.config import get_settings
from app.database.session import check_database_connection
from app.schemas.health import DatabaseHealthResponse, HealthResponse

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Application health check",
)
def health_check() -> HealthResponse:
    """Return service liveness metadata."""
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
    )


@router.get(
    "/health/db",
    response_model=DatabaseHealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Database connectivity check",
)
def database_health_check() -> DatabaseHealthResponse:
    """Verify live MySQL connectivity via SQLAlchemy."""
    check_database_connection()
    return DatabaseHealthResponse(
        status="ok",
        database="connected",
        dialect="mysql+pymysql",
    )
