"""System liveness, readiness, health and version endpoints."""

from typing import Any

from fastapi import APIRouter, Response, status

from app.core.config import get_settings
from app.shared.interfaces.health import HealthStatus
from app.shared.system.health_registry import health_registry
from app.shared.system.system_information import SystemInformation

router = APIRouter(tags=["System"])


@router.get("/health/live")
async def health_live() -> dict[str, str]:
    """Liveness check to verify that the server process is alive and responsive."""
    return {"status": "healthy"}


@router.get("/health/ready")
async def health_ready(response: Response) -> dict[str, Any]:
    """Readiness check to verify that all external dependencies are available."""
    report = await health_registry.check_health()
    if report.status == HealthStatus.UNHEALTHY:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        "status": report.status.value,
        "component": report.component_name,
        "details": report.details,
    }


@router.get("/health")
async def health(response: Response) -> dict[str, Any]:
    """General health status combining liveness and readiness metrics."""
    report = await health_registry.check_health()
    if report.status == HealthStatus.UNHEALTHY:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        "status": report.status.value,
        "liveness": "healthy",
        "readiness": report.status.value,
        "details": report.details,
    }


@router.get("/version")
async def version() -> dict[str, Any]:
    """Returns application name, version, git sha, and environment info."""

    settings = get_settings()
    sys_info = SystemInformation.load(
        service_name=settings.telemetry.service_name,
        env=settings.env,
    )
    return {
        "application_name": sys_info.application_name,
        "version": sys_info.version,
        "git_sha": sys_info.git_sha,
        "build_timestamp": sys_info.build_timestamp.isoformat(),
        "python_version": sys_info.python_version,
        "environment": sys_info.environment,
    }
