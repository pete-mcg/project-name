from pathlib import Path

import pytest

from local_rag.application.ports.document_loader import DocumentLoadError
from local_rag.infrastructure.loaders.pdf_loader import PdfLoader

FIX_DIR = Path(__file__).resolve().parents[3] / "fixtures" / "loaders"


def test_pdf_loader__default_case__extracts_text__ac_001_002_001() -> None:
    doc = PdfLoader().load(path=str(FIX_DIR / "sample.pdf"))
    assert "hello from pdf" in doc.text


def test_pdf_loader__default_case__raises_on_corrupted_file__ac_001_002_003() -> None:
    with pytest.raises(DocumentLoadError) as exc:
        PdfLoader().load(path=str(FIX_DIR / "corrupted.pdf"))
    assert exc.value.reason
