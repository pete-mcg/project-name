"""Ollama LLM chat model client."""

import json
import threading
from collections.abc import Iterable

import httpx

from local_rag.application.ports.chat_model import (
    ChatModelError,
    ModelNotAvailableError,
)


class OllamaChatModel:
    """Streams chat completions from Ollama via the generate endpoint."""

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        timeout_s: float = 120,
        client: httpx.Client | None = None,
    ) -> None:
        """Initialize the Ollama chat model client."""
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout_s = timeout_s
        self._client = client or httpx.Client(timeout=timeout_s)

    def stream(
        self,
        *,
        prompt: str,
        cancellation_event: threading.Event | None = None,
        model: str | None = None,
    ) -> Iterable[str]:
        """Stream generated text tokens from the Ollama model."""
        if cancellation_event is not None and cancellation_event.is_set():
            return
        effective_model = model or self._model
        try:
            with self._client.stream(
                "POST",
                f"{self._base_url}/api/generate",
                json={"model": effective_model, "prompt": prompt, "stream": True},
                timeout=self._timeout_s,
            ) as response:
                _ensure_success(response, model_name=effective_model)
                yield from _iter_response_tokens(
                    response, cancellation_event=cancellation_event
                )
        except httpx.TimeoutException as exc:
            raise ModelNotAvailableError(model_name=effective_model) from exc
        except (httpx.HTTPError, json.JSONDecodeError) as exc:
            raise ChatModelError(str(exc)) from exc


def _ensure_success(response: httpx.Response, *, model_name: str) -> None:
    if response.status_code == 200:
        return
    body = response.read().decode("utf-8", errors="replace")
    if response.status_code == 404 or _is_model_not_found(body):
        raise ModelNotAvailableError(model_name=model_name)
    raise ChatModelError(f"status_{response.status_code}: {body[:200]}")


def _iter_response_tokens(
    response: httpx.Response,
    *,
    cancellation_event: threading.Event | None,
) -> Iterable[str]:
    for line in response.iter_lines():
        token, done, cancelled = _read_stream_line(line, cancellation_event)
        if cancelled:
            return
        if token:
            yield token
        if done:
            return


def _read_stream_line(
    line: str,
    cancellation_event: threading.Event | None,
) -> tuple[str, bool, bool]:
    if _is_cancelled(cancellation_event):
        return "", False, True
    if not line:
        return "", False, False
    token, done = _parse_stream_line(line)
    if token and _is_cancelled(cancellation_event):
        return "", False, True
    return token, done, False


def _parse_stream_line(line: str) -> tuple[str, bool]:
    payload = json.loads(line)
    return payload.get("response", ""), payload.get("done") is True


def _is_cancelled(cancellation_event: threading.Event | None) -> bool:
    return cancellation_event is not None and cancellation_event.is_set()


def _is_model_not_found(body: str) -> bool:
    lowered = body.lower()
    return "model" in lowered and "not found" in lowered
