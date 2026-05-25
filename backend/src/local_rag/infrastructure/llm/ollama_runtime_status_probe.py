"""Probe to check Ollama LLM runtime status."""

import json

import httpx

from local_rag.application.ports.llm_runtime_status import LlmRuntimeStatus


class OllamaRuntimeStatusProbe:
    """Checks Ollama runtime availability and available models."""

    def __init__(
        self,
        *,
        base_url: str,
        start_command: str,
        timeout_s: float = 5.0,
        client: httpx.Client | None = None,
    ) -> None:
        """Initialize the Ollama status probe."""
        self._base_url = base_url.rstrip("/")
        self._start_command = start_command
        self._timeout_s = timeout_s
        self._client = client or httpx.Client(timeout=timeout_s)

    def check(self) -> LlmRuntimeStatus:
        """Check if Ollama is reachable and return available models."""
        try:
            response = self._client.get(
                f"{self._base_url}/api/tags",
                timeout=self._timeout_s,
            )
        except httpx.HTTPError as exc:
            return LlmRuntimeStatus(
                reachable=False,
                start_command=self._start_command,
                error_detail=f"connect error: {exc}",
            )
        if response.status_code != 200:
            return LlmRuntimeStatus(
                reachable=False,
                start_command=self._start_command,
                error_detail=f"unexpected status {response.status_code}",
            )
        try:
            body = response.json()
        except (json.JSONDecodeError, ValueError) as exc:
            return LlmRuntimeStatus(
                reachable=False,
                start_command=self._start_command,
                error_detail=f"failed to parse response: {exc}",
            )
        raw_models = body.get("models") if isinstance(body, dict) else None
        if not isinstance(raw_models, list):
            return LlmRuntimeStatus(
                reachable=False,
                start_command=self._start_command,
                error_detail="failed to parse response: missing 'models' field",
            )
        names: list[str] = []
        for entry in raw_models:
            if isinstance(entry, dict) and isinstance(entry.get("name"), str):
                names.append(entry["name"])
        return LlmRuntimeStatus(
            reachable=True,
            start_command=self._start_command,
            models=tuple(names),
        )
