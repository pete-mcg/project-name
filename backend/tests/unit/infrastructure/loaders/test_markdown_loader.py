from pathlib import Path

from local_rag.infrastructure.loaders.markdown_loader import MarkdownLoader

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "loaders" / "sample.md"


def test_markdown_loader__default_case__extracts_text__ac_001_002_001() -> None:
    doc = MarkdownLoader().load(path=str(FIXTURE))
    assert "hello from md" in doc.text
    assert "bullet one" in doc.text
