from pathlib import Path

from local_rag.infrastructure.loaders.docx_loader import DocxLoader

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "loaders" / "sample.docx"


def test_docx_loader__default_case__extracts_text__ac_001_002_001() -> None:
    doc = DocxLoader().load(path=str(FIXTURE))
    assert "hello from docx" in doc.text
