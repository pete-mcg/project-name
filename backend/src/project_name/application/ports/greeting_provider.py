"""Port for obtaining a greeting."""

from typing import Protocol


class GreetingProvider(Protocol):
    """Supply the greeting used by the application."""

    def get_greeting(self) -> str:
        """Return a greeting."""
        ...
