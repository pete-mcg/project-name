"""Environment-backed greeting provider."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class GreetingSettings(BaseSettings):
    """Greeting settings loaded from environment variables or a local env file."""

    model_config = SettingsConfigDict(
        env_prefix="PROJECT_NAME_",
        env_file=(".env", "../.env"),
        extra="ignore",
    )

    greeting: str = "Hello, world!"


class EnvironmentGreetingProvider:
    """Provide a greeting from Pydantic settings."""

    def __init__(self, settings: GreetingSettings | None = None) -> None:
        """Initialize the provider."""
        self._settings = settings if settings is not None else GreetingSettings()

    def get_greeting(self) -> str:
        """Return the configured greeting."""
        return self._settings.greeting
