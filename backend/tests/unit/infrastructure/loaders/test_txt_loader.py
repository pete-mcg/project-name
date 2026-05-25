from pathlib import Path

from local_rag.infrastructure.loaders.txt_loader import TxtLoader

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "loaders" / "sample.txt"


def test_ac_001_002_001_txt_loader_extracts_text() -> None:
    doc = TxtLoader().load(path=str(FIXTURE))
    assert "hello from txt" in doc.text
    assert doc.source_path == str(FIXTURE)
