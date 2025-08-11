import os

import redis.asyncio as redis

from src.ugc_benchmark_core.cache import (
    AbstractCacheConnection,
    AbstractCacheRepository,
)


class RedisCacheConnection(AbstractCacheConnection):
    def __init__(self):
        self.conn = None
        self.dsn = {
            "host": os.getenv("REDIS_HOST"),
            "port": os.getenv("REDIS_PORT"),
            "db": os.getenv("REDIS_DB"),
        }

    async def connect(self):
        self.conn = redis.Redis(**self.dsn)

    async def close(self):
        await self.conn.close()


class RedisCacheRepository(AbstractCacheRepository):
    def __init__(self, connection: RedisCacheConnection):
        super().__init__(connection)
        self.redis = None

    async def warm_up_user_likes(self, user_id, likes):
        await self.connection.connect()
        self.redis = self.connection.conn
        await self.redis.hmset_dict(f"user:{user_id}:likes", likes)

    async def warm_up_user_bookmarks(self, user_id, bookmarks):
        await self.connection.connect()
        self.redis = self.connection.conn
        await self.redis.sadd(f"user:{user_id}:bookmarks", *bookmarks)

    async def warm_up_movie_stats(self, movie_id, stats):
        await self.connection.connect()
        self.redis = self.connection.conn
        await self.redis.hmset_dict(f"movie:{movie_id}:stats", stats.__dict__)

    async def get_user_likes(self, user_id):
        await self.connection.connect()
        self.redis = self.connection.conn
        likes = await self.redis.hgetall(f"user:{user_id}:likes")
        return likes if likes else None

    async def get_user_bookmarks(self, user_id):
        await self.connection.connect()
        self.redis = self.connection.conn
        bookmarks = await self.redis.smembers(f"user:{user_id}:bookmarks")
        return bookmarks if bookmarks else None

    async def get_movie_stats(self, movie_id):
        await self.connection.connect()
        self.redis = self.connection.conn
        stats = await self.redis.hgetall(f"movie:{movie_id}:stats")
        return stats if stats else None

    async def update_user_like(self, user_id, movie_id, rating):
        await self.connection.connect()
        self.redis = self.connection.conn
        await self.redis.hset(f"user:{user_id}:likes", movie_id, rating)

    async def invalidate_movie_stats(self, movie_id):
        await self.connection.connect()
        self.redis = self.connection.conn
        await self.redis.delete(f"movie:{movie_id}:stats")

    async def invalidate_user_likes(self, user_id):
        await self.connection.connect()
        self.redis = self.connection.conn
        await self.redis.delete(f"user:{user_id}:likes")

    async def invalidate_user_bookmarks(self, user_id):
        await self.connection.connect()
        self.redis = self.connection.conn
        await self.redis.delete(f"user:{user_id}:bookmarks")
