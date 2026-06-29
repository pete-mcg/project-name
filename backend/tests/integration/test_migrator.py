import gc
import warnings
from pathlib import Path

from local_rag.infrastructure.db.migrator import run_migrations


def test_run_migrations__after_success__closes_sqlite_connection(
    tmp_path: Path,
) -> None:
    sqlite_path = tmp_path / "app.db"

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ResourceWarning)
        run_migrations(sqlite_path)
        gc.collect()

    resource_warnings = [
        warning for warning in caught if issubclass(warning.category, ResourceWarning)
    ]
    assert resource_warnings == []
