from contextlib import asynccontextmanager
from typing import List
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse

from app.dependencies import get_bookmark_service
from app.schemas.bookmark import BookmarkCreate, BookmarkResponse
from app.services.bookmark import BookmarkService

logger = structlog.get_logger(__name__)

router = APIRouter()


@asynccontextmanager
async def request_context(operation: str):
    logger.info("Starting API operation", operation=operation)
    try:
        yield
    except Exception as e:
        logger.error("Operation failed", operation=operation, error=str(e))
        raise
    finally:
        logger.info("Completed API operation", operation=operation)


@router.post("/", response_model=BookmarkResponse)
async def create_bookmark(
    bookmark_data: BookmarkCreate,
    service: BookmarkService = Depends(get_bookmark_service),  # noqa B008
):
    async with request_context("create_bookmark"):
        try:
            result = await service.create_bookmark_with_status(bookmark_data)
            status_code = (
                status.HTTP_201_CREATED if result["created"] else status.HTTP_200_OK
            )
            response = JSONResponse(
                content=result["bookmark"],
                status_code=status_code,
                headers={
                    "X-Bookmark-Status": "created" if result["created"] else "existing"
                },
            )
            return response
        except Exception as e:
            logger.exception("Failed to create bookmark", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create bookmark",
            ) from e


@router.get("/{bookmark_id}", response_model=BookmarkResponse)
async def get_bookmark(
    bookmark_id: UUID,
    service: BookmarkService = Depends(get_bookmark_service),  # noqa: B008
):
    async with request_context("get_bookmark"):
        bookmark = await service.get_bookmark(bookmark_id)
        if not bookmark:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Bookmark not found",
            )
        return bookmark


@router.delete("/{bookmark_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bookmark(
    bookmark_id: UUID,
    service: BookmarkService = Depends(get_bookmark_service),  # noqa: B008
):
    async with request_context("delete_bookmark"):
        deleted = await service.delete_bookmark(bookmark_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Bookmark not found",
            )


@router.get("/user/{user_id}", response_model=List[BookmarkResponse])
async def get_user_bookmarks(
    user_id: UUID,
    skip: int = 0,
    limit: int = 100,
    service: BookmarkService = Depends(get_bookmark_service),  # noqa: B008
):
    async with request_context("get_user_bookmarks"):
        return await service.get_user_bookmarks(user_id, skip, limit)


@router.get("/check/{user_id}/{film_id}", response_model=bool)
async def check_bookmark(
    user_id: UUID,
    film_id: UUID,
    service: BookmarkService = Depends(get_bookmark_service),  # noqa: B008
):
    async with request_context("check_bookmark"):
        return await service.is_bookmarked(user_id, film_id)
