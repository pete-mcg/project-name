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
                if response.status_code != 200:
                    body = response.read().decode("utf-8", errors="replace")
                    if response.status_code == 404 or _is_model_not_found(body):
                        raise ModelNotAvailableError(model_name=effective_model)
                    raise ChatModelError(f"status_{response.status_code}: {body[:200]}")
                for line in response.iter_lines():
                    if cancellation_event is not None and cancellation_event.is_set():
                        return
                    if not line:
                        continue
                    payload = json.loads(line)
                    token = payload.get("response", "")
                    if token:
                        if cancellation_event is not None and cancellation_event.is_set():
                            return
                        yield token
                    if payload.get("done") is True:
                        return
        except httpx.TimeoutException as exc:
            raise ModelNotAvailableError(model_name=effective_model) from exc
        except (httpx.HTTPError, json.JSONDecodeError) as exc:
            raise ChatModelError(str(exc)) from exc


def _is_model_not_found(body: str) -> bool:
    lowered = body.lower()
    return "model" in lowered and "not found" in lowered
