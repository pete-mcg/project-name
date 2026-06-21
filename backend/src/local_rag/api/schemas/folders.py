"""Folder request and response schemas."""

from datetime import datetime
from typing import Annotated

from pydantic import StringConstraints

from local_rag.api.schemas.base import ApiSchema


class AddFolderRequest(ApiSchema):
    """Request to add a folder for indexing."""

    path: Annotated[str, StringConstraints(min_length=1, strip_whitespace=True)]


class FolderResponse(ApiSchema):
    """Response representing a folder."""

    id: str
    path: str
    added_at: datetime


class ListFoldersResponse(ApiSchema):
    """Response containing a list of folders."""

    folders: list[FolderResponse]
    recovery_failed: bool


class ErrorResponse(ApiSchema):
    """Generic error response."""

    detail: str
