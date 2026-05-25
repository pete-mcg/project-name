from pathlib import Path

from local_rag.infrastructure.loaders.markdown_loader import MarkdownLoader

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "loaders" / "sample.md"


def test_ac_001_002_001_markdown_loader_extracts_text() -> None:
    doc = MarkdownLoader().load(path=str(FIXTURE))
    assert "hello from md" in doc.text
    assert "bullet one" in doc.text
