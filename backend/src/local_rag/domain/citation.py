from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Citation:
    source_filename: str
    snippet: str
    source_path: str
    chunk_id: str
    ordinal: int | None
