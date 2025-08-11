from contextlib import asynccontextmanager
from typing import List
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_like_service
from app.schemas.like import LikeCreate, LikeResponse, LikeUpdate
from app.services.like import LikeService

logger = structlog.get_logger(__name__)

router = APIRouter()


@asynccontextmanager
async def api_operation_context(operation_name: str):
    logger.info("Starting API operation", operation=operation_name)
    try:
        yield
    except Exception as e:
        logger.error("Operation failed", operation=operation_name, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error",
        ) from e
    finally:
        logger.info("Completed API operation", operation=operation_name)


@router.post("/", response_model=LikeResponse, status_code=status.HTTP_201_CREATED)
async def create_like(
    like_data: LikeCreate,
    service: LikeService = Depends(get_like_service),  # noqa: B008
):
    async with api_operation_context("create_like"):
        return await service.create_like(like_data)


@router.get("/{like_id}", response_model=LikeResponse)
async def get_like(
    like_id: UUID,
    service: LikeService = Depends(get_like_service),  # noqa: B008
):
    async with api_operation_context("get_like"):
        like = await service.get_like(like_id)
        if not like:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Like not found",
            )
        return like


@router.put("/{like_id}", response_model=LikeResponse)
async def update_like(
    like_id: UUID,
    like_data: LikeUpdate,
    service: LikeService = Depends(get_like_service),  # noqa: B008
):
    async with api_operation_context("update_like"):
        like = await service.update_like(like_id, like_data)
        if not like:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Like not found",
            )
        return like


@router.delete("/{like_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_like(
    like_id: UUID,
    service: LikeService = Depends(get_like_service),  # noqa: B008
):
    async with api_operation_context("delete_like"):
        deleted = await service.delete_like(like_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Like not found",
            )


@router.get("/film/{film_id}", response_model=List[LikeResponse])
async def get_film_likes(
    film_id: UUID,
    skip: int = 0,
    limit: int = 100,
    service: LikeService = Depends(get_like_service),  # noqa: B008
):
    async with api_operation_context("get_film_likes"):
        return await service.get_film_likes(film_id, skip, limit)


@router.get("/rating/{film_id}", response_model=float)
async def get_average_rating(
    film_id: UUID,
    service: LikeService = Depends(get_like_service),  # noqa: B008
):
    async with api_operation_context("get_average_rating"):
        try:
            return await service.get_average_rating(film_id)
        except Exception as e:
            logger.exception("Failed to calculate average rating", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to calculate rating",
            ) from e
