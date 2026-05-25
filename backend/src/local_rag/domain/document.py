"""Document domain model."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LoadedDocument:
    """A document loaded from disk with its text content."""

    source_path: str
    text: str
