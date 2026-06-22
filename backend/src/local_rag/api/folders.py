"""Folders API router for managing document source folders."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import JSONResponse

from local_rag.api.deps import get_add_folder, get_list_folders, get_remove_folder
from local_rag.api.schemas.folders import (
    AddFolderRequest,
    FolderResponse,
    ListFoldersResponse,
)
from local_rag.application.errors import (
    FolderAlreadyExistsError,
    FolderNotFoundError,
    FolderNotUsableError,
)
from local_rag.application.use_cases.add_folder import AddFolder
from local_rag.application.use_cases.list_folders import ListFolders
from local_rag.application.use_cases.remove_folder import RemoveFolder

router = APIRouter(prefix="/folders", tags=["folders"])

AddFolderDep = Annotated[AddFolder, Depends(get_add_folder)]
ListFoldersDep = Annotated[ListFolders, Depends(get_list_folders)]
RemoveFolderDep = Annotated[RemoveFolder, Depends(get_remove_folder)]


@router.post("", status_code=status.HTTP_201_CREATED, response_model=FolderResponse)
def add_folder(body: AddFolderRequest, use_case: AddFolderDep) -> FolderResponse:
    """Add a folder to the indexing queue."""
    try:
        folder = use_case(path=body.path)
    except FolderNotUsableError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FolderAlreadyExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return FolderResponse(id=folder.id, path=folder.path, added_at=folder.added_at)


@router.get("")
def list_folders(use_case: ListFoldersDep) -> JSONResponse:
    """List all indexed folders."""
    result = use_case()
    payload = ListFoldersResponse(
        folders=[
            FolderResponse(id=f.id, path=f.path, added_at=f.added_at)
            for f in result.folders
        ],
        recovery_failed=result.recovery_failed,
    )
    return JSONResponse(content=payload.model_dump(by_alias=True, mode="json"))


@router.delete("/{folder_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_folder(folder_id: str, use_case: RemoveFolderDep) -> Response:
    """Remove a folder from indexing."""
    try:
        use_case(folder_id=folder_id)
    except FolderNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
