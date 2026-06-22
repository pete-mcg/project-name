import shutil
from pathlib import Path

import pytest

from local_rag.infrastructure.fs.filesystem_walker import default_walker

FIX_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "loaders"


@pytest.fixture
def temp_folder(tmp_path: Path) -> Path:
    # Copy every committed fixture (excluding generator scripts + README) into tmp.
    for name in (
        "sample.txt",
        "sample.md",
        "sample.pdf",
        "sample.docx",
        "corrupted.pdf",
        "unsupported.png",
    ):
        shutil.copy(FIX_DIR / name, tmp_path / name)
    # nested subdir w/ extra txt to exercise recursion
    nested = tmp_path / "nested"
    nested.mkdir()
    shutil.copy(FIX_DIR / "sample.txt", nested / "sample.txt")
    return tmp_path


def _suffixes(paths: tuple[str, ...]) -> set[str]:
    return {Path(p).suffix.lower() for p in paths}


def test_ac_001_002_001_walker_returns_all_supported_files(temp_folder: Path) -> None:
    result = default_walker().walk(folder_path=str(temp_folder))
    # exclude corrupted.pdf which lands in skipped
    valid_suffixes = _suffixes(result.supported_files)
    assert {".txt", ".md", ".docx"}.issubset(valid_suffixes)


def test_ac_001_002_002_walker_skips_unsupported_types(temp_folder: Path) -> None:
    result = default_walker().walk(folder_path=str(temp_folder))
    png_skips = [s for s in result.skipped if s.path.endswith(".png")]
    assert len(png_skips) == 1
    assert png_skips[0].reason == "unsupported_type"
    # supported list still includes the 3 valid non-corrupted types
    assert any(p.endswith("sample.txt") for p in result.supported_files)
    assert any(p.endswith("sample.md") for p in result.supported_files)
    assert any(p.endswith("sample.docx") for p in result.supported_files)


def test_ac_001_002_003_walker_skips_corrupted_file_with_reason(
    temp_folder: Path,
) -> None:
    result = default_walker().walk(folder_path=str(temp_folder))
    corrupted = [s for s in result.skipped if s.path.endswith("corrupted.pdf")]
    assert len(corrupted) == 1
    assert corrupted[0].reason.startswith("parse_error")
    # corrupted PDF NOT in supported list
    assert not any(p.endswith("corrupted.pdf") for p in result.supported_files)
    # other valid files still present
    assert any(p.endswith("sample.txt") for p in result.supported_files)
    assert any(p.endswith("sample.md") for p in result.supported_files)
    assert any(p.endswith("sample.docx") for p in result.supported_files)


def test_walker_recurses_into_subdirectories(temp_folder: Path) -> None:
    result = default_walker().walk(folder_path=str(temp_folder))
    txt_paths = [p for p in result.supported_files if p.endswith(".txt")]
    assert len(txt_paths) == 2
