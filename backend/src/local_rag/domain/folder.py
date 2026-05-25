"""Folder domain model."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Folder:
    """A folder to be indexed."""

    id: str
    path: str
    added_at: datetime

    def __post_init__(self) -> None:
        """Validate that the folder path is non-empty."""
        if not self.path.strip():
            raise ValueError("Folder path must be non-empty")
