class FolderNotUsableError(Exception):
    def __init__(self, path: str, reason: str) -> None:
        super().__init__(f"Folder {path!r} not usable: {reason}")
        self.path = path
        self.reason = reason


class FolderAlreadyExistsError(Exception):
    def __init__(self, path: str) -> None:
        super().__init__(f"Folder already exists: {path!r}")
        self.path = path


class FolderNotFoundError(Exception):
    def __init__(self, folder_id: str) -> None:
        super().__init__(f"Folder not found: {folder_id!r}")
        self.folder_id = folder_id


class QuestionTooLargeError(Exception):
    """Raised when the latest user question alone exceeds the input budget."""
