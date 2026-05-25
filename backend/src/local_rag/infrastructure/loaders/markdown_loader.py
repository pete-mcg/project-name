"""Markdown document loader."""

from pathlib import Path

from local_rag.application.ports.document_loader import DocumentLoadError
from local_rag.domain.document import LoadedDocument


class MarkdownLoader:
    """Loads Markdown files with formatting preserved."""

    # Markdown source kept verbatim (no syntax stripping) so chunking downstream
    # can use heading/bullet structure if useful. YAGNI on a parser.
    def load(self, *, path: str) -> LoadedDocument:
        """Load Markdown content from a .md file."""
        try:
            text = Path(path).read_text(encoding="utf-8", errors="strict")
        except (OSError, UnicodeDecodeError) as exc:
            raise DocumentLoadError(reason=f"{type(exc).__name__}: {exc}") from exc
        return LoadedDocument(source_path=path, text=text)
