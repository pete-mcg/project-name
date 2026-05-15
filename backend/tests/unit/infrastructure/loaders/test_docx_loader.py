from pathlib import Path

from local_rag.infrastructure.loaders.docx_loader import DocxLoader

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "loaders" / "sample.docx"


def test_AC_001_002_001_docx_loader_extracts_text() -> None:
    doc = DocxLoader().load(path=str(FIXTURE))
    assert "hello from docx" in doc.text
