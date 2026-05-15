import json
import threading
from collections.abc import Iterable

import httpx

from local_rag.application.ports.chat_model import ChatModelError


class OllamaChatModel:
    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        timeout_s: float = 120,
        client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout_s = timeout_s
        self._client = client or httpx.Client(timeout=timeout_s)

    def stream(
        self,
        *,
        prompt: str,
        cancellation_event: threading.Event | None = None,
    ) -> Iterable[str]:
        if cancellation_event is not None and cancellation_event.is_set():
            return
        try:
            with self._client.stream(
                "POST",
                f"{self._base_url}/api/generate",
                json={"model": self._model, "prompt": prompt, "stream": True},
                timeout=self._timeout_s,
            ) as response:
                if response.status_code != 200:
                    raise ChatModelError(f"status_{response.status_code}: {response.text[:200]}")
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
        except (httpx.HTTPError, json.JSONDecodeError) as exc:
            raise ChatModelError(str(exc)) from exc
