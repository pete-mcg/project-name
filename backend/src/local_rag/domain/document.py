from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LoadedDocument:
    source_path: str
    text: str
