import json
from collections.abc import Callable

import httpx
import pytest

from local_rag.application.ports.chat_model import (
    ChatModelError,
    ModelNotAvailableError,
)
from local_rag.infrastructure.llm.ollama_chat_model import OllamaChatModel

HttpHandler = Callable[[httpx.Request], httpx.Response]


def _model(
    handler: HttpHandler, *, default_model: str = "phi3:mini"
) -> OllamaChatModel:
    transport = httpx.MockTransport(handler)
    client = httpx.Client(transport=transport)
    return OllamaChatModel(
        base_url="http://ollama:11434",
        model=default_model,
        client=client,
    )


def test_ollama_chat_model__stream__passes_default_model_in_request_when_no_override() -> (
    None
):
    captured: dict[str, bytes] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = request.read()
        return httpx.Response(200, text='{"response":"ok","done":true}\n')

    chat = _model(handler)
    list(chat.stream(prompt="hi"))

    body = json.loads(captured["body"])
    assert body["model"] == "phi3:mini"


def test_ollama_chat_model__stream__uses_override_model_when_passed() -> None:
    captured: dict[str, bytes] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = request.read()
        return httpx.Response(200, text='{"response":"ok","done":true}\n')

    chat = _model(handler)
    list(chat.stream(prompt="hi", model="llama3:8b"))

    body = json.loads(captured["body"])
    assert body["model"] == "llama3:8b"


def test_ollama_chat_model__timeout__raises_model_not_available_with_effective_model__ac_004_001_003() -> (
    None
):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("read timeout")

    chat = _model(handler)
    with pytest.raises(ModelNotAvailableError) as exc:
        list(chat.stream(prompt="hi", model="llama3:8b"))
    assert exc.value.model_name == "llama3:8b"


def test_ollama_chat_model__404_response__raises_model_not_available__ac_004_001_003() -> (
    None
):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, text='{"error":"model not found"}')

    chat = _model(handler)
    with pytest.raises(ModelNotAvailableError) as exc:
        list(chat.stream(prompt="hi", model="ghost"))
    assert exc.value.model_name == "ghost"


def test_ollama_chat_model__model_not_found_in_body__raises_model_not_available__ac_004_001_003() -> (
    None
):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text='{"error":"model \\"x\\" not found"}')

    chat = _model(handler)
    with pytest.raises(ModelNotAvailableError):
        list(chat.stream(prompt="hi"))


def test_ollama_chat_model__other_non_200__keeps_chat_model_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="boom")

    chat = _model(handler)
    with pytest.raises(ChatModelError) as exc:
        list(chat.stream(prompt="hi"))
    assert not isinstance(exc.value, ModelNotAvailableError)
