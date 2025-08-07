import json
import logging
import uuid
from typing import Dict, Set

import redis.asyncio as redis

from src.ugc_benchmark_core.cache import AbstractCacheRepository
from src.ugc_benchmark_core.entities import CachedUserBookmarks, CachedUserLikes, MovieStats
from src.implementations.postgres_redis.cache_connection import RedisConnection

logger = logging.getLogger(__name__)

class RedisRepository(AbstractCacheRepository):
    def __init__(self, connection: RedisConnection):
        super().__init__(connection)
        self.client: redis.Redis | None = connection.client

    def _get_user_likes_key(self, user_id: uuid.UUID) -> str:
        """Формирует ключ для лайков пользователя."""
        return f"user:{user_id}:likes"

    def _get_user_bookmarks_key(self, user_id: uuid.UUID) -> str:
        """Формирует ключ для закладок пользователя."""
        return f"user:{user_id}:bookmarks"

    def _get_movie_stats_key(self, movie_id: uuid.UUID) -> str:
        """Формирует ключ для статистики фильма."""
        return f"movie:{movie_id}:stats"

    async def warm_up_user_likes(self, user_id: uuid.UUID, likes: Dict[str, int]):
        if not self.client:
            logger.warning("Redis client не инициализирован")
            return

        key = self._get_user_likes_key(user_id)
        mapping = {str(movie_id_str): str(rating) for movie_id_str, rating in likes.items()}
        if mapping:
            await self.client.hset(key, mapping=mapping)
            logger.debug(f"Прогрет кэш лайков для пользователя {user_id}.")

    async def get_user_likes(self, user_id: uuid.UUID) -> CachedUserLikes | None:
        if not self.client:
            logger.warning("Redis client не инициализирован")
            return None

        key = self._get_user_likes_key(user_id)
        likes_dict_bytes = await self.client.hgetall(key)
        if likes_dict_bytes:
            try:
                likes = {k.decode('utf-8'): int(v.decode('utf-8')) for k, v in likes_dict_bytes.items()}
                return CachedUserLikes(user_id=user_id, likes=likes)
            except (ValueError, TypeError) as e:
                logger.warning(
                    f"Ошибка преобразования лайков "
                    f"из кэша для пользователя {user_id}: {e}"
                )
        return None

    async def warm_up_user_bookmarks(self, user_id: uuid.UUID, bookmarks: Set[str]):
        if not self.client:
            logger.warning("Redis client не инициализирован")
            return

        key = self._get_user_bookmarks_key(user_id)
        if bookmarks:
            await self.client.sadd(key, *[str(movie_id) for movie_id in bookmarks])
            logger.debug(f"Прогрет кэш закладок для пользователя {user_id}.")

    async def get_user_bookmarks(
        self, user_id: uuid.UUID
    ) -> CachedUserBookmarks | None:
        if not self.client:
            logger.warning("Redis client не инициализирован")
            return None

        key = self._get_user_bookmarks_key(user_id)
        bookmarks_set_bytes = await self.client.smembers(key)
        if bookmarks_set_bytes:
            bookmarks_set = {member.decode('utf-8') for member in bookmarks_set_bytes}
            return CachedUserBookmarks(user_id=user_id, bookmarks=bookmarks_set)
        return None

    async def warm_up_movie_stats(self, movie_id: uuid.UUID, stats: MovieStats):
        if not self.client:
            logger.warning("Redis client не инициализирован")
            return

        key = self._get_movie_stats_key(movie_id)
        stats_dict = {
            "total_likes": stats.total_likes,
            "total_dislikes": stats.total_dislikes,
            "avg_rating": stats.avg_rating,
            "total_reviews": stats.total_reviews,
        }
        await self.client.set(key, json.dumps(stats_dict))
        logger.debug(f"Прогрет кэш статистики для фильма {movie_id}.")

    async def get_movie_stats(self, movie_id: uuid.UUID) -> MovieStats | None:
        if not self.client:
            logger.warning("Redis client не инициализирован")
            return None

        key = self._get_movie_stats_key(movie_id)
        stats_json_bytes = await self.client.get(key)
        if stats_json_bytes:
            try:
                stats_dict = json.loads(stats_json_bytes.decode('utf-8'))
                return MovieStats(
                    total_likes=stats_dict.get("total_likes", 0),
                    total_dislikes=stats_dict.get("total_dislikes", 0),
                    avg_rating=stats_dict.get("avg_rating"),
                    total_reviews=stats_dict.get("total_reviews", 0),
                )
            except json.JSONDecodeError:
                logger.warning(
                    f"Ошибка десериализации кэшированной "
                    f"статистики для фильма {movie_id}"
                )
            except (TypeError, KeyError) as e:
                logger.warning(
                    f"Ошибка обработки кэшированной "
                    f"статистики для фильма {movie_id}: {e}"
                )
        return None

    async def update_user_like(self, user_id: uuid.UUID, movie_id: str, rating: int):
        if not self.client:
            logger.warning("Redis client не инициализирован")
            return

        key = self._get_user_likes_key(user_id)
        await self.client.hset(key, movie_id, rating)
        logger.debug(
            f"Обновлен лайк в кэше: user {user_id}, movie {movie_id}, rating {rating}"
        )

    async def invalidate_movie_stats(self, movie_id: uuid.UUID):
        if not self.client:
            logger.warning("Redis client не инициализирован")
            return

        key = self._get_movie_stats_key(movie_id)
        await self.client.delete(key)
        logger.debug(f"Инвалидирован кэш статистики фильма {movie_id}")

    async def invalidate_user_likes(self, user_id: uuid.UUID):
        if not self.client:
            logger.warning("Redis client не инициализирован")
            return

        key = self._get_user_likes_key(user_id)
        await self.client.delete(key)
        logger.debug(f"Инвалидирован кэш лайков пользователя {user_id}")

    async def invalidate_user_bookmarks(self, user_id: uuid.UUID):
        if not self.client:
            logger.warning("Redis client не инициализирован")
            return

        key = self._get_user_bookmarks_key(user_id)
        await self.client.delete(key)
        logger.debug(f"Инвалидирован кэш закладок пользователя {user_id}")
