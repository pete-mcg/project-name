"""Tests for the environment-backed greeting provider."""

from pathlib import Path

import pytest

from project_name.infrastructure.greeting_provider import EnvironmentGreetingProvider


def test_environment_provider__variable_is_set__returns_configured_greeting(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An environment variable overrides the default greeting."""
    monkeypatch.setenv("PROJECT_NAME_GREETING", "Hello from the environment!")

    provider = EnvironmentGreetingProvider()

    assert provider.get_greeting() == "Hello from the environment!"


def test_environment_provider__variable_is_unset__returns_default_greeting(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """The provider has a useful default when no configuration exists."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PROJECT_NAME_GREETING", raising=False)

    provider = EnvironmentGreetingProvider()

    assert provider.get_greeting() == "Hello, world!"
