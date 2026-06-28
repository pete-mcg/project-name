from local_rag.application.services.prompt_window import (
    CHARS_PER_TOKEN,
    estimate_tokens,
    trim_history,
)
from local_rag.application.use_cases.answer_question import ChatMessage


def test_prompt_window__estimate_tokens__is_deterministic_for_known_strings() -> None:
    assert estimate_tokens("") == 0
    assert estimate_tokens("abcd") == 1
    assert estimate_tokens("abcde") == 2
    assert estimate_tokens("a" * (CHARS_PER_TOKEN * 3)) == 3


def test_prompt_window__short_history_trimmed__leaves_history_unchanged() -> None:
    history = [
        ChatMessage(role="user", content="hi"),
        ChatMessage(role="assistant", content="hello"),
    ]
    result = trim_history(history, budget_tokens=1000)
    assert result == history
    assert result is not history  # returns a new list


def test_prompt_window__trim_history__drops_oldest_first_until_fits() -> None:
    history = [
        ChatMessage(role="user", content="A" * 40),
        ChatMessage(role="assistant", content="B" * 40),
        ChatMessage(role="user", content="C" * 40),
        ChatMessage(role="assistant", content="D" * 40),
    ]
    result = trim_history(history, budget_tokens=25)
    # Dropping oldest first; never reorders; result is suffix of original.
    assert result == history[-len(result) :]
    assert len(result) < len(history)


def test_prompt_window__trim_history__can_drop_all_when_budget_zero() -> None:
    history = [ChatMessage(role="user", content="anything")]
    assert trim_history(history, budget_tokens=0) == []


def test_prompt_window__trim_history__drops_one_message_at_a_time_regardless_of_role() -> (
    None
):
    history = [
        ChatMessage(role="user", content="X" * 40),
        ChatMessage(role="assistant", content="Y" * 40),
        ChatMessage(role="user", content="Z" * 40),
    ]
    result = trim_history(history, budget_tokens=15)
    assert result == history[-len(result) :]
    assert len(result) <= 2
