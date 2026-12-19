"""Entry point for the package's public API."""

from project_name.settings import GreetingSettings


def get_greeting() -> str:
    """Return the configured greeting."""
    return GreetingSettings().greeting
