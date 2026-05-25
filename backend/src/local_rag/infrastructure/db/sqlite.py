"""SQLite database connection factory."""

import sqlite3
from pathlib import Path


def connect(path: Path) -> sqlite3.Connection:
    """Create and configure a SQLite connection with Row factory and foreign key constraints."""
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn
