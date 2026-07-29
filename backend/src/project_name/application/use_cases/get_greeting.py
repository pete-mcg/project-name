"""Use case for obtaining the configured greeting."""

from project_name.application.ports.greeting_provider import GreetingProvider


class GetGreeting:
    """Obtain a greeting through the application port."""

    def __init__(self, provider: GreetingProvider) -> None:
        """Initialize the use case."""
        self._provider = provider

    def execute(self) -> str:
        """Return the configured greeting."""
        return self._provider.get_greeting()
