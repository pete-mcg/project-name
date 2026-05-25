from dataclasses import FrozenInstanceError

import pytest

from local_rag.domain.document import LoadedDocument


def test_loaded_document_holds_path_and_text() -> None:
    doc = LoadedDocument(source_path="/abs/sample.txt", text="hello")
    assert doc.source_path == "/abs/sample.txt"
    assert doc.text == "hello"


def test_loaded_document_is_frozen() -> None:
    doc = LoadedDocument(source_path="/abs/sample.txt", text="hello")
    field_name = "text"
    with pytest.raises(FrozenInstanceError):
        setattr(doc, field_name, "tampered")
