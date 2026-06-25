from itertools import pairwise

from local_rag.domain.document import LoadedDocument
from local_rag.infrastructure.chunking.recursive_chunker import (
    RecursiveCharacterChunker,
)


def _doc(text: str, path: str = "/abs/sample.txt") -> LoadedDocument:
    return LoadedDocument(source_path=path, text=text)


def test_recursive_chunker__empty_text__returns_empty_list() -> None:
    chunker = RecursiveCharacterChunker()
    assert chunker.chunk(document=_doc("")) == []
    assert chunker.chunk(document=_doc("   \n\t")) == []


def test_recursive_chunker__short_text__returns_single_chunk() -> None:
    chunker = RecursiveCharacterChunker(chunk_size=800, chunk_overlap=100)
    chunks = chunker.chunk(document=_doc("hello world"))
    assert len(chunks) == 1
    assert chunks[0].ordinal == 0
    assert chunks[0].text == "hello world"
    assert chunks[0].source_path == "/abs/sample.txt"


def test_recursive_chunker__long_text__returns_multiple_chunks_with_overlap() -> None:
    chunker = RecursiveCharacterChunker(chunk_size=50, chunk_overlap=10)
    text = "abcdefghij" * 20  # 200 chars, no separators → falls through to char split
    chunks = chunker.chunk(document=_doc(text))
    assert len(chunks) >= 2
    # consecutive chunks share overlap characters
    for prev, nxt in pairwise(chunks):
        assert prev.text[-10:] == nxt.text[:10]


def test_recursive_chunker__same_content__keeps_stable_chunk_id() -> None:
    a = RecursiveCharacterChunker()
    b = RecursiveCharacterChunker()
    doc = _doc("stable content here")
    ids_a = [c.id for c in a.chunk(document=doc)]
    ids_b = [c.id for c in b.chunk(document=doc)]
    assert ids_a == ids_b
    assert len(ids_a) > 0


def test_recursive_chunker__chunk_id__changes_when_text_changes() -> None:
    chunker = RecursiveCharacterChunker()
    a = chunker.chunk(document=_doc("text one"))
    b = chunker.chunk(document=_doc("text two"))
    assert a[0].id != b[0].id


def test_recursive_chunker__chunk_id__normalises_whitespace() -> None:
    chunker = RecursiveCharacterChunker()
    a = chunker.chunk(document=_doc("hello   world"))
    b = chunker.chunk(document=_doc("hello world"))
    assert a[0].id == b[0].id


def test_recursive_chunker__chunk_ordinals__are_sequential() -> None:
    chunker = RecursiveCharacterChunker(chunk_size=30, chunk_overlap=5)
    text = "abcdefghij" * 10
    chunks = chunker.chunk(document=_doc(text))
    assert [c.ordinal for c in chunks] == list(range(len(chunks)))
