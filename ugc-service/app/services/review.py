from contextlib import asynccontextmanager
from typing import List
from uuid import UUID

from app.repositories.review import ReviewRepository
from app.schemas.review import ReviewCreate, ReviewResponse, ReviewUpdate


class ReviewService:
    def __init__(self, repository: ReviewRepository):
        self.repository = repository

    @asynccontextmanager
    async def operation_context(self):
        """Контекстный менеджер для операций сервиса"""
        try:
            yield self
        except Exception as e:
            raise e

    async def create_review(self, review_data: ReviewCreate) -> ReviewResponse:
        async with self.operation_context():
            review = await self.repository.create(review_data)
            return ReviewResponse.model_validate(review)

    async def get_review(self, review_id: UUID) -> ReviewResponse | None:
        async with self.operation_context():
            review = await self.repository.get_by_id(review_id)
            if not review:
                return None
            return ReviewResponse.model_validate(review)

    async def update_review(
        self, review_id: UUID, review_data: ReviewUpdate
    ) -> ReviewResponse | None:
        async with self.operation_context():
            review = await self.repository.update(review_id, review_data)
            if not review:
                return None
            return ReviewResponse.model_validate(review)

    async def delete_review(self, review_id: UUID) -> bool:
        async with self.operation_context():
            return await self.repository.delete(review_id)

    async def get_film_reviews(
        self, film_id: UUID, skip: int = 0, limit: int = 100
    ) -> List[ReviewResponse]:
        async with self.operation_context():
            reviews = await self.repository.list_by_film(film_id, skip, limit)
            return [ReviewResponse.model_validate(r) for r in reviews]

    async def get_user_reviews(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> List[ReviewResponse]:
        async with self.operation_context():
            reviews = await self.repository.list_by_user(user_id, skip, limit)
            return [ReviewResponse.model_validate(r) for r in reviews]
