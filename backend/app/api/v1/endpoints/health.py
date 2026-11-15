from datetime import UTC, datetime

from fastapi import APIRouter

from app.api.deps import AppSettings, DbSession
from app.schemas.common import ErrorResponse
from app.schemas.health import DatabaseHealthResponse, HealthResponse
from app.services import health as health_service

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", response_model=HealthResponse, summary="API liveness check")
def health(settings: AppSettings) -> HealthResponse:
    """Confirms the API process is running. Does not touch the database."""
    return HealthResponse(
        status="ok",
        app=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.now(UTC),
    )


@router.get(
    "/db",
    response_model=DatabaseHealthResponse,
    responses={503: {"model": ErrorResponse, "description": "Database not reachable"}},
    summary="Database connectivity check",
)
def database_health(db: DbSession) -> DatabaseHealthResponse:
    """Runs a trivial query against MySQL. Returns 503 if the database is unreachable."""
    health_service.check_database(db)
    return DatabaseHealthResponse(status="ok", database="connected")
