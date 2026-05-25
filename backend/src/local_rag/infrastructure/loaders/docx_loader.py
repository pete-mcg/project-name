"""Word document loader."""

from docx import Document
from docx.opc.exceptions import PackageNotFoundError

from local_rag.application.ports.document_loader import DocumentLoadError
from local_rag.domain.document import LoadedDocument


class DocxLoader:
    """Loads text content from .docx Word files."""

    def load(self, *, path: str) -> LoadedDocument:
        """Extract text content from a Word document."""
        try:
            doc = Document(path)
            text = "\n".join(p.text for p in doc.paragraphs)
        except (PackageNotFoundError, OSError, ValueError) as exc:
            raise DocumentLoadError(reason=f"{type(exc).__name__}: {exc}") from exc
        except Exception as exc:
            raise DocumentLoadError(reason=f"{type(exc).__name__}: {exc}") from exc
        return LoadedDocument(source_path=path, text=text)
