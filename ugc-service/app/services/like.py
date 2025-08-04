from typing import List
from uuid import UUID
from contextlib import asynccontextmanager

from app.repositories.like import LikeRepository
from app.schemas.like import LikeCreate, LikeUpdate, LikeResponse
from app.models.like import Like


class LikeService:
    def __init__(self, repository: LikeRepository):
        self.repository = repository

    @asynccontextmanager
    async def transaction_context(self):
        try:
            # добавить логику транзакций
            yield self
        except Exception as e:
            # откат транзакции при необходимости
            raise e

    async def create_like(self, like_data: LikeCreate) -> LikeResponse:
        async with self.transaction_context():
            like = await self.repository.create(like_data)
            return LikeResponse.model_validate(like)


    async def get_like(self, like_id: UUID) -> LikeResponse | None:
        async with self.transaction_context():
            like = await self.repository.get_by_id(like_id)
            if not like:
                return None
            return LikeResponse.model_validate(like)


    async def update_like(self, like_id: UUID, like_data: LikeUpdate) -> LikeResponse | None:
        async with self.transaction_context():
            like = await self.repository.update(like_id, like_data)
            if not like:
                return None
            return LikeResponse.model_validate(like)


    async def delete_like(self, like_id: UUID) -> bool:
        async with self.transaction_context():
            return await self.repository.delete(like_id)


    async def get_film_likes(self, film_id: UUID, skip: int = 0, limit: int = 100) -> List[LikeResponse]:
        async with self.transaction_context():
            likes = await self.repository.list_by_film(film_id, skip, limit)
            return [LikeResponse.model_validate(l) for l in likes]


    async def get_average_rating(self, film_id: UUID) -> float:
        async with self.transaction_context():
            return await self.repository.get_average_rating(film_id)