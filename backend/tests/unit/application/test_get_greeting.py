"""Tests for the greeting use case."""

from project_name.application.use_cases.get_greeting import GetGreeting


class FakeGreetingProvider:
    """Greeting provider used by the unit test."""

    def get_greeting(self) -> str:
        """Return a deterministic greeting."""
        return "Hello from a fake!"


def test_get_greeting__provider_returns_value__returns_same_value() -> None:
    """The use case returns the value supplied through its port."""
    get_greeting = GetGreeting(FakeGreetingProvider())

    assert get_greeting.execute() == "Hello from a fake!"
