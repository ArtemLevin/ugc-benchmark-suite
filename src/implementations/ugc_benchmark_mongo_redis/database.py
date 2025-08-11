from dataclasses import asdict
from uuid import UUID

from config import config
from faker import Faker
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from ugc_benchmark_core.database import (
    AbstractDatabaseConnection,
    AbstractDatabaseRepository,
)
from ugc_benchmark_core.entities import (
    Bookmark,
    Like,
    Movie,
    MovieStats,
    Review,
    ReviewLike,
    ReviewStats,
    User,
)

fake = Faker("ru_RU")


class MongoConnection(AbstractDatabaseConnection):
    """
    Интерфейс Mongo для соединения с БД.
    """

    def __init__(
        self, user: str, password: str, host: str, port: int, db_name: str
    ) -> None:
        self.uri = f"mongodb://{user}:{password}@{host}:{port}"
        self.db_name = db_name
        self.client: AsyncIOMotorClient | None = None
        self.db: AsyncIOMotorDatabase | None = None

    async def connect(self):
        self.client = AsyncIOMotorClient(self.uri)
        self.db = self.client[self.db_name]

        # тестирование подключения (добавить логирование)
        await self.client.admin.command("ping")

    async def close(self) -> None:
        if self.client:
            self.client.close()


class MongoRepository(AbstractDatabaseRepository):
    def __init__(self, connection: AbstractDatabaseConnection):
        self.connection = connection

    @property
    def db(self):
        return self.connection.db

    # --- Users ---
    async def create_user(self, user: User) -> None:
        await self.db.users.insert_one(asdict(user))

    async def get_random_user_id(self) -> UUID | None:
        user = await self.db.users.aggregate([{"$sample": {"size": 1}}]).to_list(1)
        if user:
            return user[0]["_id"]
        return None

    async def has_any_users(self) -> bool:
        return await self.db.users.count_documents({}) >= config.num_users

    # --- Movies ---
    async def create_movie(self, movie: Movie) -> None:
        await self.db.movies.insert_one(asdict(movie))

    async def get_random_movie_id(self) -> UUID | None:
        movie = await self.db.movies.aggregate([{"$sample": {"size": 1}}]).to_list(1)
        if movie:
            return movie[0]["_id"]
        return None

    async def has_any_movies(self) -> bool:
        return await self.db.movies.count_documents({}) >= config.num_movies

    # --- Likes ---
    async def add_or_update_like(self, like: Like) -> Like:
        await self.db.likes.update_one(
            {"user_id": like.user_id, "movie_id": like.movie_id},
            {"$set": {"rating": like.rating, "timestamp": like.timestamp}},
            upsert=True,
        )

    async def remove_like(self, user_id: UUID, movie_id: UUID) -> bool:
        await self.db.likes.delete_one({"user_id": user_id, "movie_id": movie_id})

    async def get_user_likes_from_db(self, user_id: UUID) -> list:
        return await self.db.likes.find({"user_id": user_id}).to_list()

    async def get_movie_stats(self, movie_id: UUID) -> MovieStats:
        pipeline = [
            {"$match": {"movie_id": str(movie_id)}},
            {
                "$group": {
                    "_id": "$movie_id",
                    "total_likes": {"$sum": {"$cond": [{"$gt": ["$rating", 5]}, 1, 0]}},
                    "total_dislikes": {
                        "$sum": {"$cond": [{"$lte": ["$rating", 5]}, 1, 0]}
                    },
                    "avg_rating": {"$avg": "$rating"},
                }
            },
        ]
        agg = await self.db.likes.aggregate(pipeline).to_list(1)
        if agg:
            doc = agg[0]
            return MovieStats(
                total_likes=doc["total_likes"],
                total_dislikes=doc["total_dislikes"],
                avg_rating=doc["avg_rating"],
                total_reviews=await self.db.reviews.count_documents(
                    {"movie_id": str(movie_id)}
                ),
            )
        return MovieStats()

    # --- Reviews ---
    async def create_review(self, review: Review) -> None:
        await self.db.reviews.insert_one(asdict(review))

    async def add_or_update_review_like(self, review_like: ReviewLike) -> ReviewLike:
        await self.db.review_likes.update_one(
            {"user_id": review_like.user_id, "review_id": review_like.review_id},
            {
                "$set": {
                    "rating": review_like.rating,
                    "timestamp": review_like.timestamp,
                }
            },
            upsert=True,
        )

    async def remove_review_like(self, user_id: UUID, review_id: UUID) -> bool:
        await self.db.review_likes.delete_one(
            {"user_id": user_id, "review_id": review_id}
        )

    async def get_review_stats(self, review_id: UUID) -> ReviewStats:
        pipeline = [
            {"$match": {"review_id": str(review_id)}},
            {
                "$group": {
                    "_id": "$review_id",
                    "total_likes": {"$sum": {"$cond": [{"$gt": ["$rating", 5]}, 1, 0]}},
                    "total_dislikes": {
                        "$sum": {"$cond": [{"$lte": ["$rating", 5]}, 1, 0]}
                    },
                    "avg_rating": {"$avg": "$rating"},
                    "total_ratings": {"$sum": 1},
                }
            },
        ]

        agg = await self.db.review_likes.aggregate(pipeline).to_list(1)

        if agg:
            data = agg[0]
            return ReviewStats(
                total_likes=data["total_likes"],
                total_dislikes=data["total_dislikes"],
                avg_rating=data["avg_rating"],
                total_ratings=data["total_ratings"],
            )
        return ReviewStats()

    # --- Bookmarks ---
    async def get_user_bookmarks_from_db(self, user_id: UUID) -> list:
        return await self.db.bookmarks.find({"user_id": user_id}).to_list()

    async def add_bookmark(self, bookmark: Bookmark) -> bool:
        await self.db.bookmarks.insert_one(asdict(bookmark))

    async def remove_bookmark(self, user_id: UUID, movie_id: UUID) -> bool:
        await self.db.bookmarks.delete_one({"user_id": user_id, "movie_id": movie_id})

    # --- Data Generation Helpers ---
    async def bulk_insert_users(self, users: list[User]):
        if users:
            await self.db.users.insert_many([asdict(user) for user in users])

    async def bulk_insert_movies(self, movies: list[Movie]):
        if movies:
            await self.db.movies.insert_many([asdict(movie) for movie in movies])

    async def bulk_insert_likes(self, likes: list[Like]):
        if likes:
            await self.db.likes.insert_many([asdict(like) for like in likes])

    async def bulk_insert_bookmarks(self, bookmarks: list[Bookmark]):
        if bookmarks:
            await self.db.bookmarks.insert_many(
                [asdict(bookmark) for bookmark in bookmarks]
            )

    async def bulk_insert_reviews(self, reviews: list[Review]):
        if reviews:
            await self.db.reviews.insert_many([asdict(review) for review in reviews])

    async def bulk_insert_review_likes(self, review_likes: list[ReviewLike]):
        if review_likes:
            await self.db.review_likes.insert_many(
                [asdict(review_like) for review_like in review_likes]
            )
