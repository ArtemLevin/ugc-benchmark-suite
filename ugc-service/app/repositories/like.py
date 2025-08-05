from datetime import datetime, timezone
from typing import List
from uuid import UUID

from app.models.like import Like
from app.repositories.base import BaseRepository
from app.schemas.like import LikeCreate, LikeUpdate


class LikeRepository(BaseRepository[Like]):
    async def create(self, like_data: LikeCreate) -> Like:
        existing = await Like.find_one(
            Like.user_id == like_data.user_id, Like.film_id == like_data.film_id
        )
        if existing:
            updated_like = await self.update(
                existing.id, LikeUpdate(rating=like_data.rating)
            )
            if updated_like is not None:
                return updated_like
            else:
                pass

        like = Like(**like_data.model_dump())
        await like.insert()
        return like

    async def get_by_id(self, id: UUID) -> Like | None:
        return await Like.get(id)

    async def get_by_user_and_film(self, user_id: UUID, film_id: UUID) -> Like | None:
        return await Like.find_one(Like.user_id == user_id, Like.film_id == film_id)

    async def update(self, id: UUID, like_data: LikeUpdate) -> Like | None:
        like = await self.get_by_id(id)
        if not like:
            return None

        await like.set(like_data.model_dump(exclude_unset=True))
        like.updated_at = datetime.now(timezone.utc)
        return like

    async def delete(self, id: UUID) -> bool:
        like = await self.get_by_id(id)
        if not like:
            return False
        await like.delete()
        return True

    async def list(self, skip: int = 0, limit: int = 100) -> List[Like]:
        return await Like.find_all().skip(skip).limit(limit).to_list()

    async def list_by_film(
        self, film_id: UUID, skip: int = 0, limit: int = 100
    ) -> List[Like]:
        return (
            await Like.find(Like.film_id == film_id).skip(skip).limit(limit).to_list()
        )

    async def get_average_rating(self, film_id: UUID) -> float:
        pipeline = [
            {"$match": {"film_id": film_id}},
            {"$group": {"_id": None, "avg_rating": {"$avg": "$rating"}}},
        ]
        result = await Like.aggregate(pipeline).to_list()
        return result[0]["avg_rating"] if result else 0.0
