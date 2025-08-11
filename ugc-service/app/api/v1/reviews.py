from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_review_service
from app.schemas.review import ReviewCreate, ReviewResponse, ReviewUpdate
from app.services.review import ReviewService

router = APIRouter()


@router.post("/", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def create_review(
    review_data: ReviewCreate,
    service: ReviewService = Depends(get_review_service),  # noqa: B008
):
    try:
        return await service.create_review(review_data)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        ) from e


@router.get("/{review_id}", response_model=ReviewResponse)
async def get_review(
    review_id: UUID,
    service: ReviewService = Depends(get_review_service),  # noqa: B008
):
    review = await service.get_review(review_id)
    if not review:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Review not found"
        )
    return review


@router.put("/{review_id}", response_model=ReviewResponse)
async def update_review(
    review_id: UUID,
    review_data: ReviewUpdate,
    service: ReviewService = Depends(get_review_service),  # noqa: B008
):
    review = await service.update_review(review_id, review_data)
    if not review:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Review not found"
        )
    return review


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(
    review_id: UUID,
    service: ReviewService = Depends(get_review_service),  # noqa: B008
):
    deleted = await service.delete_review(review_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Review not found"
        )


@router.get("/film/{film_id}", response_model=List[ReviewResponse])
async def get_film_reviews(
    film_id: UUID,
    skip: int = 0,
    limit: int = 100,
    service: ReviewService = Depends(get_review_service),  # noqa: B008
):
    return await service.get_film_reviews(film_id, skip, limit)


@router.get("/user/{user_id}", response_model=List[ReviewResponse])
async def get_user_reviews(
    user_id: UUID,
    skip: int = 0,
    limit: int = 100,
    service: ReviewService = Depends(get_review_service),  # noqa: B008
):
    return await service.get_user_reviews(user_id, skip, limit)
