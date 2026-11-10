"""Greeting HTTP endpoint."""

from fastapi import APIRouter
from pydantic import BaseModel

from project_name.application.use_cases.get_greeting import GetGreeting


class GreetingResponse(BaseModel):
    """Response returned by the greeting endpoint."""

    message: str


def create_greeting_router(get_greeting: GetGreeting) -> APIRouter:
    """Create a router backed by the supplied greeting use case."""
    router = APIRouter()

    @router.get("/greeting", response_model=GreetingResponse)
    def greeting() -> GreetingResponse:
        """Return the configured greeting."""
        return GreetingResponse(message=get_greeting.execute())

    return router
