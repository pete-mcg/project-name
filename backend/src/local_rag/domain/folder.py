from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Folder:
    id: str
    path: str
    added_at: datetime

    def __post_init__(self) -> None:
        if not self.path.strip():
            raise ValueError("Folder path must be non-empty")
