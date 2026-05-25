"""Application-level errors."""


class FolderNotUsableError(Exception):
    """Raised when a folder cannot be indexed."""

    def __init__(self, path: str, reason: str) -> None:
        """Initialize error with folder path and reason."""
        super().__init__(f"Folder {path!r} not usable: {reason}")
        self.path = path
        self.reason = reason


class FolderAlreadyExistsError(Exception):
    """Raised when folder is already tracked."""

    def __init__(self, path: str) -> None:
        """Initialize error with folder path."""
        super().__init__(f"Folder already exists: {path!r}")
        self.path = path


class FolderNotFoundError(Exception):
    """Raised when folder does not exist."""

    def __init__(self, folder_id: str) -> None:
        """Initialize error with folder id."""
        super().__init__(f"Folder not found: {folder_id!r}")
        self.folder_id = folder_id


class QuestionTooLargeError(Exception):
    """Raised when the latest user question alone exceeds the input budget."""
