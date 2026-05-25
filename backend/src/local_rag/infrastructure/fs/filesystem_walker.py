"""Filesystem walker for discovering and validating documents."""

import os
from collections.abc import Mapping
from pathlib import Path

from local_rag.application.ports.document_loader import DocumentLoaderPort, DocumentLoadError
from local_rag.application.ports.filesystem_walker import SkippedFile, WalkResult
from local_rag.infrastructure.loaders.docx_loader import DocxLoader
from local_rag.infrastructure.loaders.markdown_loader import MarkdownLoader
from local_rag.infrastructure.loaders.pdf_loader import PdfLoader
from local_rag.infrastructure.loaders.txt_loader import TxtLoader


class FilesystemWalker:
    """Recursively walks folders and validates documents using configured loaders."""

    # The walker invokes loaders during the walk solely to detect parse errors
    # up-front so corrupt files land in the indexing summary (AC-001-002-003).
    # T1.4's IngestOne re-loads when chunking; carrying loaded text forward is
    # YAGNI given expected file sizes.
    def __init__(self, loaders: Mapping[str, DocumentLoaderPort]) -> None:
        """Initialize with file extension to loader mappings."""
        self._loaders = {ext.lower(): loader for ext, loader in loaders.items()}

    def walk(self, *, folder_path: str) -> WalkResult:
        """Discover and validate all loadable files in the folder and subdirectories."""
        supported: list[str] = []
        skipped: list[SkippedFile] = []
        root = Path(folder_path)
        for entry in root.rglob("*"):
            if not entry.is_file():
                continue
            abs_path = str(entry.resolve())
            if not os.access(entry, os.R_OK):
                skipped.append(SkippedFile(path=abs_path, reason="unreadable"))
                continue
            loader = self._loaders.get(entry.suffix.lower())
            if loader is None:
                skipped.append(SkippedFile(path=abs_path, reason="unsupported_type"))
                continue
            try:
                loader.load(path=abs_path)
            except DocumentLoadError as err:
                skipped.append(SkippedFile(path=abs_path, reason=f"parse_error: {err.reason}"))
                continue
            supported.append(abs_path)
        return WalkResult(supported_files=tuple(supported), skipped=tuple(skipped))


def default_walker() -> FilesystemWalker:
    """Create a walker with standard loaders for txt, md, pdf, and docx files."""
    return FilesystemWalker(
        {
            ".txt": TxtLoader(),
            ".md": MarkdownLoader(),
            ".pdf": PdfLoader(),
            ".docx": DocxLoader(),
        }
    )
