"""Clock infrastructure port."""

from datetime import datetime
from typing import Protocol


class ClockPort(Protocol):
    """Current time provider adapter port."""

    def now(self) -> datetime:
        """Return the current datetime."""
        ...
