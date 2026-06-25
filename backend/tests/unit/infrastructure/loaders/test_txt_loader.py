from pathlib import Path

from local_rag.infrastructure.loaders.txt_loader import TxtLoader

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "loaders" / "sample.txt"


def test_txt_loader__default_case__extracts_text__ac_001_002_001() -> None:
    doc = TxtLoader().load(path=str(FIXTURE))
    assert "hello from txt" in doc.text
    assert doc.source_path == str(FIXTURE)
