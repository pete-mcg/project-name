"""SQLite schema migration runner."""

import logging
from pathlib import Path

from yoyo import get_backend, read_migrations

log = logging.getLogger(__name__)

MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def run_migrations(sqlite_path: Path) -> None:
    """Apply pending migrations to the SQLite database."""
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    backend = get_backend(f"sqlite:///{sqlite_path}")
    migrations = read_migrations(str(MIGRATIONS_DIR))
    try:
        with backend.lock():
            backend.apply_migrations(backend.to_apply(migrations))
        log.info("migrations applied (db=%s)", sqlite_path)
    except Exception:
        log.exception("migration run failed (db=%s)", sqlite_path)
        raise
