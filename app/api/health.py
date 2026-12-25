from typing import Literal

from fastapi import APIRouter, Response, status
from pydantic import BaseModel

from app.services.health import get_health

router = APIRouter()


class HealthResponse(BaseModel):
    status: Literal["healthy", "unhealthy"]
    parts: dict[str, Literal["up", "down"]]


@router.get("/health", responses={503: {"model": HealthResponse}})
def read_health(response: Response) -> HealthResponse:
    health = get_health()
    if not health.healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthResponse(
        status="healthy" if health.healthy else "unhealthy",
        parts={name: "up" if up else "down" for name, up in health.parts.items()},
    )
