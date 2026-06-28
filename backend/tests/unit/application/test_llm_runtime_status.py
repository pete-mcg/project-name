import dataclasses

import pytest

from local_rag.application.ports.llm_runtime_status import LlmRuntimeStatus


def test_llm_runtime_status__reachable_default_created__has_empty_models_and_no_error_detail() -> (
    None
):
    status = LlmRuntimeStatus(reachable=True, start_command="ollama serve")
    assert status.reachable is True
    assert status.models == ()
    assert status.error_detail is None
    assert status.start_command == "ollama serve"


def test_llm_runtime_status__unreachable_created_with_detail__has_error_detail_and_no_models() -> (
    None
):
    status = LlmRuntimeStatus(
        reachable=False,
        start_command="ollama serve",
        error_detail="connect refused",
    )
    assert status.reachable is False
    assert status.models == ()
    assert status.error_detail == "connect refused"


def test_llm_runtime_status__models__are_tuple() -> None:
    status = LlmRuntimeStatus(
        reachable=True,
        start_command="ollama serve",
        models=("phi3:mini", "all-minilm:22m"),
    )
    assert status.models == ("phi3:mini", "all-minilm:22m")
    assert isinstance(status.models, tuple)


def test_llm_runtime_status__frozen_dataclass__cannot_be_mutated() -> None:
    status = LlmRuntimeStatus(reachable=True, start_command="ollama serve")
    assert dataclasses.is_dataclass(status)
    field_name = "reachable"
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(status, field_name, False)
