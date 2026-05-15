import os
from pathlib import Path

from local_rag.application.ports.folder_repository import FilesystemProbePort


class FilesystemProbe(FilesystemProbePort):
    def is_readable_directory(self, *, path: str) -> bool:
        p = Path(path)
        return p.is_dir() and os.access(p, os.R_OK)
