"""Composition root for the backend application."""

from project_name.application.ports.greeting_provider import GreetingProvider
from project_name.application.use_cases.get_greeting import GetGreeting
from project_name.infrastructure.greeting_provider import EnvironmentGreetingProvider


def create_get_greeting(
    greeting_provider: GreetingProvider | None = None,
) -> GetGreeting:
    """Wire the greeting use case to its infrastructure adapter."""
    provider = (
        greeting_provider
        if greeting_provider is not None
        else EnvironmentGreetingProvider()
    )
    return GetGreeting(provider)
