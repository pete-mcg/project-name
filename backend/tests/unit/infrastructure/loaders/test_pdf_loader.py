from pathlib import Path

import pytest

from local_rag.application.ports.document_loader import DocumentLoadError
from local_rag.infrastructure.loaders.pdf_loader import PdfLoader

FIX_DIR = Path(__file__).resolve().parents[3] / "fixtures" / "loaders"


def test_ac_001_002_001_pdf_loader_extracts_text() -> None:
    doc = PdfLoader().load(path=str(FIX_DIR / "sample.pdf"))
    assert "hello from pdf" in doc.text


def test_ac_001_002_003_pdf_loader_raises_on_corrupted_file() -> None:
    with pytest.raises(DocumentLoadError) as exc:
        PdfLoader().load(path=str(FIX_DIR / "corrupted.pdf"))
    assert exc.value.reason
