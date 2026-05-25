"""Filesystem probing adapter for checking directory accessibility."""

import os
from pathlib import Path

from local_rag.application.ports.folder_repository import FilesystemProbePort


class FilesystemProbe(FilesystemProbePort):
    """Checks if directories are readable and accessible."""

    def is_readable_directory(self, *, path: str) -> bool:
        """Check if the given path is a readable directory."""
        p = Path(path)
        return p.is_dir() and os.access(p, os.R_OK)
