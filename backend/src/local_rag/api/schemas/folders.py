"""Folder request and response schemas."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class AddFolderRequest(BaseModel):
    """Request to add a folder for indexing."""

    path: Annotated[str, StringConstraints(min_length=1, strip_whitespace=True)]


class FolderResponse(BaseModel):
    """Response representing a folder."""

    id: str
    path: str
    added_at: datetime


class ListFoldersResponse(BaseModel):
    """Response containing a list of folders."""

    model_config = ConfigDict(populate_by_name=True)

    folders: list[FolderResponse]
    recovery_failed: bool = Field(alias="recoveryFailed")


class ErrorResponse(BaseModel):
    """Generic error response."""

    detail: str
