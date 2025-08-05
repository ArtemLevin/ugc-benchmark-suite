from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from typing import Generic, List, TypeVar
from uuid import UUID

T = TypeVar("T")


class BaseRepository(ABC, Generic[T]):
    @abstractmethod
    async def create(self, obj: T) -> T:
        pass

    @abstractmethod
    async def get_by_id(self, id: UUID) -> T | None:
        pass

    @abstractmethod
    async def update(self, id: UUID, obj: T) -> T | None:
        pass

    @abstractmethod
    async def delete(self, id: UUID) -> bool:
        pass

    @abstractmethod
    async def list(self, skip: int = 0, limit: int = 100) -> List[T]:
        pass

    @asynccontextmanager
    async def transaction(self):
        try:
            yield self
        except Exception as e:
            raise e
