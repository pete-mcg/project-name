"""Chunk domain model."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Chunk:
    """A text chunk from a document."""

    id: str
    source_path: str
    ordinal: int
    text: str
