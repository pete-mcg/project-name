from concurrent.futures import ThreadPoolExecutor

import pytest

from local_rag.application.services.chat_cancellation_registry import (
    ChatCancellationRegistry,
)


def test_chat_cancellation_registry__register__returns_handle_and_get_finds_it() -> (
    None
):
    registry = ChatCancellationRegistry()

    handle = registry.register("message-1")

    assert handle.message_id == "message-1"
    assert handle.cancelled.is_set() is False
    assert registry.get("message-1") == handle


def test_chat_cancellation_registry__duplicate_registration__raises() -> None:
    registry = ChatCancellationRegistry()
    registry.register("message-1")

    with pytest.raises(ValueError, match="message_id already registered"):
        registry.register("message-1")


def test_chat_cancellation_registry__unregister__removes_handle() -> None:
    registry = ChatCancellationRegistry()
    registry.register("message-1")

    registry.unregister("message-1")

    assert registry.get("message-1") is None


def test_chat_cancellation_registry__concurrent_distinct_registrations__do_not_collide() -> (
    None
):
    registry = ChatCancellationRegistry()

    def register(index: int) -> None:
        registry.register(f"message-{index}")

    with ThreadPoolExecutor(max_workers=10) as executor:
        list(executor.map(register, range(50)))

    assert all(registry.get(f"message-{index}") is not None for index in range(50))


def test_chat_cancellation_registry__stop_active_message_sets_cancelled_and__returns_active() -> (
    None
):
    registry = ChatCancellationRegistry()
    handle = registry.register("message-1")

    result = registry.stop("message-1")

    assert result == "active"
    assert handle.cancelled.is_set() is True


def test_chat_cancellation_registry__stop_unknown_message__returns_not_found() -> None:
    registry = ChatCancellationRegistry()

    result = registry.stop("message-1")

    assert result == "not_found"


def test_chat_cancellation_registry__stop_finished_message__returns_finished() -> None:
    registry = ChatCancellationRegistry()
    registry.register("message-1")
    registry.unregister("message-1")

    result = registry.stop("message-1")

    assert result == "finished"


def test_chat_cancellation_registry__message_unregistered__marks_finished_for_idempotent_stop() -> (
    None
):
    registry = ChatCancellationRegistry()
    registry.register("message-1")

    registry.unregister("message-1")

    assert registry.get("message-1") is None
    assert registry.stop("message-1") == "finished"
