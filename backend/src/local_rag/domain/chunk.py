from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Chunk:
    id: str
    source_path: str
    ordinal: int
    text: str
