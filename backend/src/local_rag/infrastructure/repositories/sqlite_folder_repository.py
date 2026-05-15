import sqlite3
from collections.abc import Callable
from datetime import datetime

from local_rag.application.errors import FolderAlreadyExistsError
from local_rag.application.ports.folder_repository import (
    FolderListResult,
    FolderRepositoryPort,
)
from local_rag.domain.folder import Folder

ConnectionFactory = Callable[[], sqlite3.Connection]


class SqliteFolderRepository(FolderRepositoryPort):
    def __init__(self, connect: ConnectionFactory) -> None:
        self._connect = connect

    def add(self, *, folder: Folder) -> None:
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    "INSERT INTO folders(id, path, added_at) VALUES (?, ?, ?)",
                    (folder.id, folder.path, folder.added_at.isoformat()),
                )
        except sqlite3.IntegrityError as exc:
            raise FolderAlreadyExistsError(folder.path) from exc
        finally:
            conn.close()

    def list(self) -> FolderListResult:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT id, path, added_at FROM folders ORDER BY added_at ASC"
            ).fetchall()
        finally:
            conn.close()

        valid: list[Folder] = []
        recovery_failed = False
        for row in rows:
            try:
                valid.append(
                    Folder(
                        id=row["id"],
                        path=row["path"],
                        added_at=datetime.fromisoformat(row["added_at"]),
                    )
                )
            except (ValueError, TypeError):
                recovery_failed = True
                continue
        return FolderListResult(folders=tuple(valid), recovery_failed=recovery_failed)

    def get(self, *, folder_id: str) -> Folder | None:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT id, path, added_at FROM folders WHERE id = ?", (folder_id,)
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        return Folder(
            id=row["id"],
            path=row["path"],
            added_at=datetime.fromisoformat(row["added_at"]),
        )

    def delete(self, *, folder_id: str) -> bool:
        conn = self._connect()
        try:
            with conn:
                cur = conn.execute("DELETE FROM folders WHERE id = ?", (folder_id,))
                return cur.rowcount == 1
        finally:
            conn.close()
