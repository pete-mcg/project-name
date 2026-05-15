from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class AddFolderRequest(BaseModel):
    path: Annotated[str, StringConstraints(min_length=1, strip_whitespace=True)]


class FolderResponse(BaseModel):
    id: str
    path: str
    added_at: datetime


class ListFoldersResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    folders: list[FolderResponse]
    recovery_failed: bool = Field(alias="recoveryFailed")


class ErrorResponse(BaseModel):
    detail: str
