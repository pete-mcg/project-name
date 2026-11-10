"""Health HTTP endpoint."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def get_health() -> dict[str, str]:
    """Report that the application is running."""
    return {"status": "ok"}
