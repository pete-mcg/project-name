from collections.abc import Callable

import httpx

from local_rag.infrastructure.llm.ollama_runtime_status_probe import (
    OllamaRuntimeStatusProbe,
)

HttpHandler = Callable[[httpx.Request], httpx.Response]


def _make_probe(handler: HttpHandler) -> OllamaRuntimeStatusProbe:
    transport = httpx.MockTransport(handler)
    client = httpx.Client(transport=transport)
    return OllamaRuntimeStatusProbe(
        base_url="http://ollama:11434",
        start_command="ollama serve",
        client=client,
    )


def test_ollama_runtime_status_probe__reachable__returns_models_list_and_no_error() -> (
    None
):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/api/tags"
        return httpx.Response(
            200,
            json={"models": [{"name": "phi3:mini"}, {"name": "all-minilm:22m"}]},
        )

    probe = _make_probe(handler)
    status = probe.check()

    assert status.reachable is True
    assert status.models == ("phi3:mini", "all-minilm:22m")
    assert status.error_detail is None
    assert status.start_command == "ollama serve"


def test_ollama_runtime_status_probe__non_200__returns_unreachable_with_status_in_detail() -> (
    None
):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="boom")

    status = _make_probe(handler).check()
    assert status.reachable is False
    assert status.models == ()
    assert status.error_detail is not None
    assert "500" in status.error_detail


def test_ollama_runtime_status_probe__connect_error__returns_unreachable_with_detail() -> (
    None
):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    status = _make_probe(handler).check()
    assert status.reachable is False
    assert status.models == ()
    assert status.error_detail
    assert (
        "refused" in status.error_detail.lower()
        or "connect" in status.error_detail.lower()
    )


def test_ollama_runtime_status_probe__malformed_json__returns_unreachable_with_parse_detail() -> (
    None
):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="not-json")

    status = _make_probe(handler).check()
    assert status.reachable is False
    assert status.error_detail
    assert (
        "parse" in status.error_detail.lower() or "json" in status.error_detail.lower()
    )


def test_ollama_runtime_status_probe__missing_models_key__returns_unreachable_with_parse_detail() -> (
    None
):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"unexpected": True})

    status = _make_probe(handler).check()
    assert status.reachable is False
    assert status.error_detail
    assert (
        "parse" in status.error_detail.lower()
        or "models" in status.error_detail.lower()
    )


def test_ollama_runtime_status_probe__called_repeatedly__hits_transport_without_internal_cache() -> (
    None
):
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(200, json={"models": [{"name": "phi3:mini"}]})

    probe = _make_probe(handler)
    probe.check()
    probe.check()
    probe.check()
    assert calls["n"] == 3
