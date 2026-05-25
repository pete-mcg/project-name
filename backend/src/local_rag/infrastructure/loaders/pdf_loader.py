"""PDF document loader."""

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from local_rag.application.ports.document_loader import DocumentLoadError
from local_rag.domain.document import LoadedDocument


class PdfLoader:
    """Loads text content from PDF files."""

    def load(self, *, path: str) -> LoadedDocument:
        """Extract text content from a PDF file."""
        try:
            reader = PdfReader(path)
            parts = [(page.extract_text() or "") for page in reader.pages]
        except (PyPdfError, OSError, ValueError) as exc:
            raise DocumentLoadError(reason=f"{type(exc).__name__}: {exc}") from exc
        except Exception as exc:  # defensive: pypdf sometimes raises bare Exception
            raise DocumentLoadError(reason=f"{type(exc).__name__}: {exc}") from exc
        return LoadedDocument(source_path=path, text="\n".join(parts))
