import json
import logging

from src.ugc_benchmark_core.cache import AbstractCacheRepository

logger = logging.getLogger(__name__)


class RedisRepository(AbstractCacheRepository):
    def __init__(self, connection):
        self.connection = connection

    async def warm_up_user_likes(self, user_id, likes):
        if not likes:
            return

        key = f"user:{user_id}:likes"
        mapping = {like.movie_id: like.rating for like in likes}

        str_mapping = {str(k): str(v) for k, v in mapping.items()}

        await self.connection.client.hset(key, mapping=str_mapping)

    async def get_user_likes(self, user_id):
        key = f"user:{user_id}:likes"
        result = await self.connection.client.hgetall(key)

        # Convert back to integers
        return {str(k): int(v) for k, v in result.items()}

    async def warm_up_user_bookmarks(self, user_id, movie_ids):
        if not movie_ids:
            return

        key = f"user:{user_id}:bookmarks"
        await self.connection.client.sadd(key, *[str(movie_id) for movie_id in movie_ids])

    async def get_user_bookmarks(self, user_id):
        key = f"user:{user_id}:bookmarks"
        result = await self.connection.client.smembers(key)
        return {str(member) for member in result}

    async def warm_up_movie_stats(self, movie_id, stats):
        key = f"movie:{movie_id}:stats"
        data = json.dumps({
            'likes': stats.likes,
            'dislikes': stats.dislikes,
            'average_rating': stats.average_rating
        })
        await self.connection.client.set(key, data)

    async def get_movie_stats(self, movie_id):
        key = f"movie:{movie_id}:stats"
        data = await self.connection.client.get(key)

        if data:
            obj = json.loads(data)
            return {
                'likes': obj['likes'],
                'dislikes': obj['dislikes'],
                'average_rating': obj['average_rating']
            }
        return None

    async def update_user_like(self, user_id, movie_id, rating):
        key = f"user:{user_id}:likes"
        await self.connection.client.hset(key, str(movie_id), str(rating))

    async def invalidate_movie_stats(self, movie_id):
        key = f"movie:{movie_id}:stats"
        await self.connection.client.delete(key)

    async def invalidate_user_likes(self, user_id):
        key = f"user:{user_id}:likes"
        await self.connection.client.delete(key)

    async def invalidate_user_bookmarks(self, user_id):
        key = f"user:{user_id}:bookmarks"
        await self.connection.client.delete(key)