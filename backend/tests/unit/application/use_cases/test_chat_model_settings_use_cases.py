import pytest

from local_rag.application.ports.llm_runtime_status import LlmRuntimeStatus
from local_rag.application.use_cases.get_selected_chat_model import (
    GetSelectedChatModel,
)
from local_rag.application.use_cases.list_available_chat_models import (
    AvailableChatModels,
    ListAvailableChatModels,
)
from local_rag.application.use_cases.select_chat_model import SelectChatModel


class FakeRepo:
    def __init__(self) -> None:
        self.store: dict[str, str] = {}

    def get(self, *, key: str) -> str | None:
        return self.store.get(key)

    def set(self, *, key: str, value: str) -> None:
        self.store[key] = value


class FakeProbe:
    def __init__(self, status: LlmRuntimeStatus) -> None:
        self._status = status

    def check(self) -> LlmRuntimeStatus:
        return self._status


def test_chat_model_settings_use_cases__get_with_empty_repo__returns_default() -> None:
    repo = FakeRepo()
    uc = GetSelectedChatModel(repo=repo, default="phi3:mini")
    assert uc() == "phi3:mini"


def test_chat_model_settings_use_cases__get_after_select__returns_chosen__ac_004_001_001() -> (
    None
):
    repo = FakeRepo()
    SelectChatModel(repo=repo)(name="llama3:8b")
    assert GetSelectedChatModel(repo=repo, default="phi3:mini")() == "llama3:8b"


def test_chat_model_settings_use_cases__model_name_has_whitespace__strips_whitespace() -> (
    None
):
    repo = FakeRepo()
    SelectChatModel(repo=repo)(name="  phi3:mini  ")
    assert repo.store["chat_model"] == "phi3:mini"


def test_chat_model_settings_use_cases__select__rejects_empty_name() -> None:
    with pytest.raises(ValueError):
        SelectChatModel(repo=FakeRepo())(name="")


def test_chat_model_settings_use_cases__select__rejects_whitespace_only_name() -> None:
    with pytest.raises(ValueError):
        SelectChatModel(repo=FakeRepo())(name="   ")


def test_chat_model_settings_use_cases__list__returns_empty_models_when_probe_reports_none__ac_004_001_002() -> (
    None
):
    probe = FakeProbe(
        LlmRuntimeStatus(reachable=True, start_command="ollama serve", models=())
    )
    result = ListAvailableChatModels(probe=probe)()
    assert result == AvailableChatModels(
        reachable=True, models=(), start_command="ollama serve"
    )


def test_chat_model_settings_use_cases__list__returns_unreachable_with_empty_models__ac_004_001_002() -> (
    None
):
    probe = FakeProbe(
        LlmRuntimeStatus(
            reachable=False, start_command="ollama serve", error_detail="down"
        )
    )
    result = ListAvailableChatModels(probe=probe)()
    assert result.reachable is False
    assert result.models == ()
    assert result.start_command == "ollama serve"
