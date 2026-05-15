import json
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

    def stream(self, *, prompt: str) -> Iterable[str]:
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
                    if not line:
                        continue
                    payload = json.loads(line)
                    token = payload.get("response", "")
                    if token:
                        yield token
                    if payload.get("done") is True:
                        return
        except (httpx.HTTPError, json.JSONDecodeError) as exc:
            raise ChatModelError(str(exc)) from exc
