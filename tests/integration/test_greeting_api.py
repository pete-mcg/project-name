from pathlib import Path

import pytest

from project_name import get_greeting


def test_get_greeting__without_configuration__returns_default_greeting(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PROJECT_NAME_GREETING", raising=False)

    assert get_greeting() == "Hello, world!"


def test_get_greeting__environment_variable_is_set__returns_configured_greeting(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PROJECT_NAME_GREETING", "Hello from the environment!")

    assert get_greeting() == "Hello from the environment!"


def test_get_greeting__dotenv_file_exists__returns_configured_greeting(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PROJECT_NAME_GREETING", raising=False)
    (tmp_path / ".env").write_text(
        'PROJECT_NAME_GREETING="Hello from a file!"\n', encoding="utf-8"
    )

    assert get_greeting() == "Hello from a file!"
