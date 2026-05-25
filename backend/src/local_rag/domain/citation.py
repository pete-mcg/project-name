"""Citation domain model."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Citation:
    """A citation to a source with snippet and location."""

    source_filename: str
    snippet: str
    source_path: str
    chunk_id: str
    ordinal: int | None
