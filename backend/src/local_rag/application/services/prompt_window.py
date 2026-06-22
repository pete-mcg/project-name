"""Prompt window and token estimation utilities."""

from local_rag.application.use_cases.answer_question import ChatMessage

# Why: phi3:mini BPE tokeniser is not exposed offline. A char-based heuristic is
# deterministic, model-agnostic, and unit-testable. 4 chars/token approximates
# English-text tokenisation closely enough for budgeting decisions.
CHARS_PER_TOKEN = 4


def estimate_tokens(text: str) -> int:
    """Estimate token count using a character-based heuristic."""
    if not text:
        return 0
    return (len(text) + CHARS_PER_TOKEN - 1) // CHARS_PER_TOKEN


def trim_history(
    history: list[ChatMessage],
    *,
    budget_tokens: int,
) -> list[ChatMessage]:
    """Trim chat history to fit within a token budget."""
    remaining = list(history)
    while remaining and _history_tokens(remaining) > budget_tokens:
        remaining.pop(0)
    return remaining


def _history_tokens(history: list[ChatMessage]) -> int:
    """Calculate total tokens in chat history."""
    return sum(
        estimate_tokens(f"{message.role}: {message.content}") for message in history
    )
