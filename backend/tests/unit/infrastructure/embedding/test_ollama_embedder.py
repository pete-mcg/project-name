import json
from collections.abc import Callable

import httpx
import pytest

from local_rag.application.ports.embedder import EmbedderError
from local_rag.infrastructure.embedding.ollama_embedder import OllamaEmbedder

HttpHandler = Callable[[httpx.Request], httpx.Response]


def _client(handler: HttpHandler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_ollama_embedder__empty_texts__returns_empty_no_http() -> None:
    def handler(request: httpx.Request) -> httpx.Response:  # pragma: no cover
        raise AssertionError("should not be called")

    embedder = OllamaEmbedder(base_url="http://x", model="m", client=_client(handler))
    assert embedder.embed(texts=[]) == []


def test_ollama_embedder__embed_called__posts_to_api_embed_with_model_and_input() -> (
    None
):
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"embeddings": [[0.1, 0.2], [0.3, 0.4]]})

    embedder = OllamaEmbedder(
        base_url="http://ollama:11434", model="all-minilm:22m", client=_client(handler)
    )
    out = embedder.embed(texts=["a", "b"])
    assert out == [[0.1, 0.2], [0.3, 0.4]]
    assert seen["url"] == "http://ollama:11434/api/embed"
    assert seen["body"] == {"model": "all-minilm:22m", "input": ["a", "b"]}


def test_ollama_embedder__embed__raises_embedder_error_on_http_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom")

    embedder = OllamaEmbedder(base_url="http://x", model="m", client=_client(handler))
    with pytest.raises(EmbedderError) as exc:
        embedder.embed(texts=["a"])
    assert "http_error" in exc.value.reason


def test_ollama_embedder__embed__raises_embedder_error_on_non_200() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="server died")

    embedder = OllamaEmbedder(base_url="http://x", model="m", client=_client(handler))
    with pytest.raises(EmbedderError) as exc:
        embedder.embed(texts=["a"])
    assert "status_500" in exc.value.reason


def test_ollama_embedder__embed__raises_embedder_error_on_length_mismatch() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"embeddings": [[0.1]]})

    embedder = OllamaEmbedder(base_url="http://x", model="m", client=_client(handler))
    with pytest.raises(EmbedderError):
        embedder.embed(texts=["a", "b"])
