import threading

import pytest

from local_rag.application.services.chat_cancellation_registry import ChatCancellationRegistry


def test_register_returns_handle_and_get_finds_it() -> None:
    registry = ChatCancellationRegistry()

    handle = registry.register("message-1")

    assert handle.message_id == "message-1"
    assert handle.cancelled.is_set() is False
    assert registry.get("message-1") == handle


def test_duplicate_registration_raises() -> None:
    registry = ChatCancellationRegistry()
    registry.register("message-1")

    with pytest.raises(ValueError, match="message_id already registered"):
        registry.register("message-1")


def test_unregister_removes_handle() -> None:
    registry = ChatCancellationRegistry()
    registry.register("message-1")

    registry.unregister("message-1")

    assert registry.get("message-1") is None


def test_concurrent_distinct_registrations_do_not_collide() -> None:
    registry = ChatCancellationRegistry()
    errors: list[Exception] = []

    def register(index: int) -> None:
        try:
            registry.register(f"message-{index}")
        except Exception as exc:  # pragma: no cover - assertion reports failures
            errors.append(exc)

    threads = [threading.Thread(target=register, args=(index,)) for index in range(50)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=2)

    assert errors == []
    assert all(registry.get(f"message-{index}") is not None for index in range(50))


def test_stop_active_message_sets_cancelled_and_returns_active() -> None:
    registry = ChatCancellationRegistry()
    handle = registry.register("message-1")

    result = registry.stop("message-1")

    assert result == "active"
    assert handle.cancelled.is_set() is True


def test_stop_unknown_message_returns_not_found() -> None:
    registry = ChatCancellationRegistry()

    result = registry.stop("message-1")

    assert result == "not_found"


def test_stop_finished_message_returns_finished() -> None:
    registry = ChatCancellationRegistry()
    registry.register("message-1")
    registry.unregister("message-1")

    result = registry.stop("message-1")

    assert result == "finished"


def test_unregister_marks_message_finished_for_idempotent_stop() -> None:
    registry = ChatCancellationRegistry()
    registry.register("message-1")

    registry.unregister("message-1")

    assert registry.get("message-1") is None
    assert registry.stop("message-1") == "finished"
