"""System clock implementation for UTC time."""

from datetime import UTC, datetime


class SystemClock:
    """Provides current system time in UTC."""

    def now(self) -> datetime:
        """Return the current UTC time."""
        return datetime.now(UTC)
