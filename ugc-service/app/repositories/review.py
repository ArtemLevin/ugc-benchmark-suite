from datetime import datetime, timezone
from typing import List
from uuid import UUID

from app.models.review import Review
from app.repositories.base import BaseRepository
from app.schemas.review import ReviewCreate, ReviewUpdate


class ReviewRepository(BaseRepository[Review]):
    async def create(self, review_data: ReviewCreate) -> Review:
        review = Review(**review_data.model_dump())
        await review.insert()
        return review

    async def get_by_id(self, id: UUID) -> Review | None:
        return await Review.get(id)

    async def update(self, id: UUID, review_data: ReviewUpdate) -> Review | None:
        review = await self.get_by_id(id)
        if not review:
            return None

        await review.set(review_data.model_dump(exclude_unset=True))
        review.updated_at = datetime.now(timezone.utc)
        return review

    async def delete(self, id: UUID) -> bool:
        review = await self.get_by_id(id)
        if not review:
            return False
        await review.delete()
        return True

    async def list(self, skip: int = 0, limit: int = 100) -> List[Review]:
        return await Review.find_all().skip(skip).limit(limit).to_list()

    async def list_by_film(
        self, film_id: UUID, skip: int = 0, limit: int = 100
    ) -> List[Review]:
        return (
            await Review.find(Review.film_id == film_id)
            .skip(skip)
            .limit(limit)
            .to_list()
        )

    async def list_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> List[Review]:
        return (
            await Review.find(Review.user_id == user_id)
            .skip(skip)
            .limit(limit)
            .to_list()
        )
