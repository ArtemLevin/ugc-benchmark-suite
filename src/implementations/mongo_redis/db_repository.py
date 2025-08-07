import logging
import uuid
from typing import List

from bson import Binary
from motor.motor_asyncio import AsyncIOMotorDatabase

from src.implementations.mongo_redis.db_connection import MongoDbConnection
from src.ugc_benchmark_core.database import AbstractDatabaseRepository
from src.ugc_benchmark_core.entities import (
    Bookmark,
    Like,
    Movie,
    MovieStats,
    Review,
    ReviewLike,
    ReviewStats,
    User,
)

logger = logging.getLogger(__name__)


class MongoDbRepository(AbstractDatabaseRepository):
    def __init__(self, connection: MongoDbConnection):
        super().__init__(connection)
        self.db: AsyncIOMotorDatabase = connection.db

    async def create_user(self, user: User) -> User:
        await self.db["users"].insert_one(
            {"_id": Binary.from_uuid(user.id), "name": user.name}
        )
        return user

    async def get_random_user_id(self) -> uuid.UUID | None:
        pipeline = [{"$sample": {"size": 1}}]
        cursor = self.db["users"].aggregate(pipeline)
        async for doc in cursor:
            return uuid.UUID(bytes=doc["_id"])
        return None

    async def create_movie(self, movie: Movie) -> Movie:
        await self.db["movies"].insert_one(
            {"_id": Binary.from_uuid(movie.id), "title": movie.title}
        )
        return movie

    async def get_random_movie_id(self) -> uuid.UUID | None:
        pipeline = [{"$sample": {"size": 1}}]
        cursor = self.db["movies"].aggregate(pipeline)
        async for doc in cursor:
            return uuid.UUID(bytes=doc["_id"])
        return None

    async def add_or_update_like(self, like: Like) -> Like:
        await self.db["likes"].replace_one(
            {
                "user_id": Binary.from_uuid(like.user_id),
                "movie_id": Binary.from_uuid(like.movie_id),
            },
            {
                "user_id": Binary.from_uuid(like.user_id),
                "movie_id": Binary.from_uuid(like.movie_id),  #
                "rating": like.rating,
                "timestamp": like.timestamp,
            },
            upsert=True,
        )
        return like

    async def remove_like(self, user_id: uuid.UUID, movie_id: uuid.UUID) -> bool:
        result = await self.db["likes"].delete_one(
            {
                "user_id": Binary.from_uuid(user_id),
                "movie_id": Binary.from_uuid(movie_id),
            }
        )
        return result.deleted_count > 0

    async def get_movie_stats(self, movie_id: uuid.UUID) -> MovieStats:
        pipeline = [
            {"$match": {"movie_id": Binary.from_uuid(movie_id)}},
            {
                "$group": {
                    "_id": None,
                    "total_likes": {
                        "$sum": {"$cond": [{"$gte": ["$rating", 6]}, 1, 0]}
                    },
                    "total_dislikes": {
                        "$sum": {"$cond": [{"$lt": ["$rating", 6]}, 1, 0]}
                    },
                    "avg_rating": {"$avg": "$rating"},
                    "total_reviews": {"$sum": 1},
                }
            },
        ]
        cursor = self.db["likes"].aggregate(pipeline)
        stats_doc = await cursor.to_list(length=1)
        if stats_doc:
            doc = stats_doc[0]
            return MovieStats(
                total_likes=doc.get("total_likes", 0),
                total_dislikes=doc.get("total_dislikes", 0),
                avg_rating=doc.get("avg_rating"),
                total_reviews=doc.get("total_reviews", 0),
            )
        else:
            return MovieStats()

    async def create_review(self, review: Review) -> Review:
        await self.db["reviews"].insert_one(
            {
                "_id": Binary.from_uuid(review.id),
                "movie_id": Binary.from_uuid(review.movie_id),
                "user_id": Binary.from_uuid(review.user_id),
                "text": review.text,
                "created_at": review.created_at,
            }
        )
        return review

    async def add_or_update_review_like(self, review_like: ReviewLike) -> ReviewLike:
        await self.db["review_likes"].replace_one(
            {
                "user_id": Binary.from_uuid(review_like.user_id),
                "review_id": review_like.review_id,
            },
            {
                "user_id": Binary.from_uuid(review_like.user_id),
                "review_id": review_like.review_id,
                "rating": review_like.rating,
                "timestamp": review_like.timestamp,
            },
            upsert=True,
        )
        return review_like

    async def remove_review_like(self, user_id: uuid.UUID, review_id: str) -> bool:
        result = await self.db["review_likes"].delete_one(
            {"user_id": Binary.from_uuid(user_id), "review_id": review_id}
        )
        return result.deleted_count > 0

    async def get_review_stats(self, review_id: str) -> ReviewStats:
        pipeline = [
            {"$match": {"review_id": review_id}},
            {
                "$group": {
                    "_id": None,
                    "total_likes": {
                        "$sum": {"$cond": [{"$gte": ["$rating", 6]}, 1, 0]}
                    },
                    "total_dislikes": {
                        "$sum": {"$cond": [{"$lt": ["$rating", 6]}, 1, 0]}
                    },
                    "avg_rating": {"$avg": "$rating"},
                    "total_ratings": {"$sum": 1},
                }
            },
        ]
        cursor = self.db["review_likes"].aggregate(pipeline)
        stats_doc = await cursor.to_list(length=1)
        if stats_doc:
            doc = stats_doc[0]
            return ReviewStats(
                total_likes=doc.get("total_likes", 0),
                total_dislikes=doc.get("total_dislikes", 0),
                avg_rating=doc.get("avg_rating"),
                total_ratings=doc.get("total_ratings", 0),
            )
        else:
            return ReviewStats()

    async def add_bookmark(self, bookmark: Bookmark) -> bool:
        try:
            await self.db["bookmarks"].insert_one(
                {
                    "user_id": Binary.from_uuid(bookmark.user_id),
                    "movie_id": Binary.from_uuid(bookmark.movie_id),
                    "timestamp": bookmark.timestamp,
                }
            )
            return True
        except Exception:
            return False

    async def remove_bookmark(self, user_id: uuid.UUID, movie_id: uuid.UUID) -> bool:
        result = await self.db["bookmarks"].delete_one(
            {
                "user_id": Binary.from_uuid(user_id),
                "movie_id": Binary.from_uuid(movie_id),
            }
        )
        return result.deleted_count > 0

    async def bulk_insert_users(self, users: List[User]):
        if not users:
            return
        docs = [{"_id": Binary.from_uuid(u.id), "name": u.name} for u in users]
        await self.db["users"].insert_many(docs, ordered=False)

    async def bulk_insert_movies(self, movies: List[Movie]):
        if not movies:
            return
        docs = [{"_id": Binary.from_uuid(m.id), "title": m.title} for m in movies]
        await self.db["movies"].insert_many(docs, ordered=False)

    async def bulk_insert_likes(self, likes: List[Like]):
        if not likes:
            return
        docs = [
            {
                "user_id": Binary.from_uuid(like.user_id),
                "movie_id": Binary.from_uuid(like.movie_id),
                "rating": like.rating,
                "timestamp": like.timestamp,
            }
            for like in likes
        ]
        await self.db["likes"].insert_many(docs, ordered=False)

    async def bulk_insert_bookmarks(self, bookmarks: List[Bookmark]):
        if not bookmarks:
            return
        docs = [
            {
                "user_id": Binary.from_uuid(b.user_id),
                "movie_id": Binary.from_uuid(b.movie_id),
                "timestamp": b.timestamp,
            }
            for b in bookmarks
        ]
        await self.db["bookmarks"].insert_many(docs, ordered=False)

    async def bulk_insert_reviews(self, reviews: List[Review]):
        if not reviews:
            return
        docs = [
            {
                "_id": Binary.from_uuid(r.id),
                "movie_id": Binary.from_uuid(r.movie_id),
                "user_id": Binary.from_uuid(r.user_id),
                "text": r.text,
                "created_at": r.created_at,
            }
            for r in reviews
        ]
        await self.db["reviews"].insert_many(docs, ordered=False)

    async def bulk_insert_review_likes(self, review_likes: List[ReviewLike]):
        if not review_likes:
            return
        docs = [
            {
                "user_id": Binary.from_uuid(rl.user_id),
                "review_id": rl.review_id,
                "rating": rl.rating,
                "timestamp": rl.timestamp,
            }
            for rl in review_likes
        ]
        await self.db["review_likes"].insert_many(docs, ordered=False)
