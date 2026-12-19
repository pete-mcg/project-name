"""Greeting configuration."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class GreetingSettings(BaseSettings):
    """Greeting settings loaded from environment variables or a local env file."""

    model_config = SettingsConfigDict(
        env_prefix="PROJECT_NAME_",
        env_file=".env",
        extra="ignore",
    )

    greeting: str = "Hello, world!"
