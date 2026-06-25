import dataclasses

import pytest

from local_rag.domain.chunk import Chunk


def test_chunk__default_case__round_trip() -> None:
    chunk = Chunk(id="abc", source_path="/p", ordinal=0, text="hello")
    assert chunk.id == "abc"
    assert chunk.source_path == "/p"
    assert chunk.ordinal == 0
    assert chunk.text == "hello"


def test_chunk__default_case__is_frozen() -> None:
    chunk = Chunk(id="abc", source_path="/p", ordinal=0, text="hello")
    field_name = "id"
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(chunk, field_name, "xyz")
