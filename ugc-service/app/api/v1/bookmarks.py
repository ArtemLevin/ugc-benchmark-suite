from contextlib import asynccontextmanager
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.dependencies import get_bookmark_service
from app.schemas.bookmark import BookmarkCreate, BookmarkResponse
from app.services.bookmark import BookmarkService

router = APIRouter()


@asynccontextmanager
async def request_context(request: Request, operation: str):
    """Контекстный менеджер для обработки запросов"""
    print(f"Starting {operation} operation")
    try:
        yield
    except Exception as e:
        print(f"Error in {operation}: {str(e)}")
        raise e
    finally:
        print(f"Completed {operation} operation")


@router.post("/", response_model=BookmarkResponse, status_code=status.HTTP_201_CREATED)
async def create_bookmark(
    bookmark_data: BookmarkCreate,
    service: BookmarkService = Depends(get_bookmark_service),  # noqa: B008
    request: Request = None,
):
    async with request_context(request, "create_bookmark"):
        try:
            return await service.create_bookmark(bookmark_data)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
            ) from e


@router.get("/{bookmark_id}", response_model=BookmarkResponse)
async def get_bookmark(
    bookmark_id: UUID,
    service: BookmarkService = Depends(get_bookmark_service),  # noqa: B008
    request: Request = None,
):
    async with request_context(request, "get_bookmark"):
        bookmark = await service.get_bookmark(bookmark_id)
        if not bookmark:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Bookmark not found"
            )
        return bookmark


@router.delete("/{bookmark_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bookmark(
    bookmark_id: UUID,
    service: BookmarkService = Depends(get_bookmark_service),  # noqa: B008
    request: Request = None,
):
    async with request_context(request, "delete_bookmark"):
        deleted = await service.delete_bookmark(bookmark_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Bookmark not found"
            )


@router.get("/user/{user_id}", response_model=List[BookmarkResponse])
async def get_user_bookmarks(
    user_id: UUID,
    skip: int = 0,
    limit: int = 100,
    service: BookmarkService = Depends(get_bookmark_service),  # noqa: B008
    request: Request = None,
):
    async with request_context(request, "get_user_bookmarks"):
        return await service.get_user_bookmarks(user_id, skip, limit)


@router.get("/check/{user_id}/{film_id}", response_model=bool)
async def check_bookmark(
    user_id: UUID,
    film_id: UUID,
    service: BookmarkService = Depends(get_bookmark_service),  # noqa: B008
    request: Request = None,
):
    async with request_context(request, "check_bookmark"):
        return await service.is_bookmarked(user_id, film_id)
