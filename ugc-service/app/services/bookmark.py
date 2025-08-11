from contextlib import asynccontextmanager
from typing import Any, Dict, List
from uuid import UUID

from app.repositories.bookmark import BookmarkRepository
from app.schemas.bookmark import BookmarkCreate, BookmarkResponse


class BookmarkService:
    def __init__(self, repository: BookmarkRepository):
        self.repository = repository

    async def create_bookmark_with_status(
        self, bookmark_data: BookmarkCreate
    ) -> Dict[str, Any]:
        """
        Создаёт закладку и возвращает:
        {
            "bookmark": {...},
            "created": True/False
        }
        """
        async with self._get_operation_context() as _:
            existing = await self.repository.get_by_user_and_film(
                bookmark_data.user_id, bookmark_data.film_id
            )
            if existing:
                return {
                    "bookmark": BookmarkResponse.model_validate(existing).model_dump(),
                    "created": False,
                }
            new_bookmark = await self.repository.create(bookmark_data)
            return {
                "bookmark": BookmarkResponse.model_validate(new_bookmark).model_dump(),
                "created": True,
            }

    async def create_bookmark(self, bookmark_data: BookmarkCreate) -> BookmarkResponse:
        result = await self.create_bookmark_with_status(bookmark_data)
        return BookmarkResponse.model_validate(result["bookmark"])

    async def get_bookmark(self, bookmark_id: UUID) -> BookmarkResponse | None:
        async with self._get_operation_context() as _:
            bookmark = await self.repository.get_by_id(bookmark_id)
            if not bookmark:
                return None
            return BookmarkResponse.model_validate(bookmark)

    async def delete_bookmark(self, bookmark_id: UUID) -> bool:
        async with self._get_operation_context() as _:
            return await self.repository.delete(bookmark_id)

    async def get_user_bookmarks(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> List[BookmarkResponse]:
        async with self._get_operation_context() as _:
            bookmarks = await self.repository.list_by_user(user_id, skip, limit)
            return [BookmarkResponse.model_validate(b) for b in bookmarks]

    async def is_bookmarked(self, user_id: UUID, film_id: UUID) -> bool:
        async with self._get_operation_context() as _:
            bookmark = await self.repository.get_by_user_and_film(user_id, film_id)
            return bookmark is not None

    @asynccontextmanager
    async def _get_operation_context(self):
        try:
            yield self
        except Exception as e:
            raise e
