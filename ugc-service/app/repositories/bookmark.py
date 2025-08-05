from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import List
from uuid import UUID

from app.models.bookmark import Bookmark
from app.repositories.base import BaseRepository
from app.schemas.bookmark import BookmarkCreate


class BookmarkRepository(BaseRepository[Bookmark]):
    async def create(self, bookmark_data: BookmarkCreate) -> Bookmark:
        existing = await Bookmark.find_one(
            Bookmark.user_id == bookmark_data.user_id,
            Bookmark.film_id == bookmark_data.film_id,
        )
        if existing:
            return existing

        bookmark = Bookmark(**bookmark_data.model_dump())
        await bookmark.insert()
        return bookmark

    async def get_by_id(self, id: UUID) -> Bookmark | None:
        return await Bookmark.get(id)

    async def get_by_user_and_film(
        self, user_id: UUID, film_id: UUID
    ) -> Bookmark | None:
        return await Bookmark.find_one(
            Bookmark.user_id == user_id, Bookmark.film_id == film_id
        )

    async def update(self, id: UUID, bookmark_data: dict) -> Bookmark | None:
        bookmark = await self.get_by_id(id)
        if not bookmark:
            return None

        await bookmark.set(bookmark_data)
        bookmark.updated_at = datetime.now(timezone.utc)
        return bookmark

    async def delete(self, id: UUID) -> bool:
        bookmark = await self.get_by_id(id)
        if not bookmark:
            return False
        await bookmark.delete()
        return True

    async def list(self, skip: int = 0, limit: int = 100) -> List[Bookmark]:
        return await Bookmark.find_all().skip(skip).limit(limit).to_list()

    async def list_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> List[Bookmark]:
        return (
            await Bookmark.find(Bookmark.user_id == user_id)
            .skip(skip)
            .limit(limit)
            .to_list()
        )

    @asynccontextmanager
    async def with_cache(self, cache_manager):
        try:
            yield self, cache_manager
        except Exception as e:
            raise e
