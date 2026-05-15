import httpx

from local_rag.application.ports.embedder import EmbedderError


class OllamaEmbedder:
    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        timeout_s: float = 60.0,
        client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._client = client or httpx.Client(timeout=timeout_s)

    def embed(self, *, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        try:
            response = self._client.post(
                f"{self._base_url}/api/embed",
                json={"model": self._model, "input": texts},
            )
        except httpx.HTTPError as exc:
            raise EmbedderError(reason=f"http_error: {exc}") from exc
        if response.status_code != 200:
            raise EmbedderError(reason=f"status_{response.status_code}: {response.text[:200]}")
        payload = response.json()
        embeddings = payload.get("embeddings")
        if not isinstance(embeddings, list) or len(embeddings) != len(texts):
            raise EmbedderError(reason=f"invalid_response: expected {len(texts)} embeddings")
        return embeddings
