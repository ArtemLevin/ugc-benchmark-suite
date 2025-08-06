import asyncio
import logging
import uuid
from datetime import datetime, timedelta
import random
from ugc_benchmark_core.entities import Bookmark, Like, Movie, Review, ReviewLike, User
from implementations.mongo_redis.db_repository import MongoDbRepository
from ugc_benchmark_core.config import AbstractBenchmarkConfig
from ugc_benchmark_core.data_generator import AbstractDataGenerator
logger = logging.getLogger(__name__)

class MongoRedisDataGenerator(AbstractDataGenerator):
    def __init__(self, config: AbstractBenchmarkConfig, db_repo: MongoDbRepository):
        super().__init__(config, db_repo)
        self.db_repo: MongoDbRepository = db_repo

    async def generate(self):
        logger.info("Начало генерации данных...")
        logger.info(f"Генерация {self.config.num_users} пользователей...")
        users = [
            User(id=uuid.uuid4(), name=f"User_{i}")
            for i in range(self.config.num_users)
        ]
        await self.db_repo.bulk_insert_users(users)
        logger.info("Пользователи созданы.")

        logger.info(f"Генерация {self.config.num_movies} фильмов...")
        movies = [
            Movie(id=uuid.uuid4(), title=f"Movie_{i}")
            for i in range(self.config.num_movies)
        ]
        await self.db_repo.bulk_insert_movies(movies)
        logger.info("Фильмы созданы.")

        logger.info(f"Генерация лайков ({self.config.likes_per_user} на пользователя)...")
        likes_batch = []
        batch_size = 10000
        for user in users:
            liked_movie_ids = random.sample([str(movie.id) for movie in movies], k=min(self.config.likes_per_user, len(movies)))
            for movie_id_str in liked_movie_ids:
                movie_id = uuid.UUID(movie_id_str)
                like = Like(
                    user_id=user.id,
                    movie_id=movie_id,
                    rating=random.randint(0, 10),
                    timestamp=datetime.utcnow() - timedelta(days=random.randint(0, 365))
                )
                likes_batch.append(like)
                if len(likes_batch) >= batch_size:
                    await self.db_repo.bulk_insert_likes(likes_batch)
                    logger.debug(f"Вставлен батч лайков размером {len(likes_batch)}")
                    likes_batch = []
        if likes_batch:
            await self.db_repo.bulk_insert_likes(likes_batch)
            logger.debug(f"Вставлен последний батч лайков размером {len(likes_batch)}")
        logger.info("Лайки созданы.")

        logger.info(f"Генерация закладок ({self.config.bookmarks_per_user} на пользователя)...")
        bookmarks_batch = []
        batch_size = 10000
        for user in users:
            bookmarked_movie_ids = random.sample([str(movie.id) for movie in movies], k=min(self.config.bookmarks_per_user, len(movies)))
            for movie_id_str in bookmarked_movie_ids:
                movie_id = uuid.UUID(movie_id_str)
                bookmark = Bookmark(
                    user_id=user.id,
                    movie_id=movie_id,
                    timestamp=datetime.utcnow() - timedelta(days=random.randint(0, 365))
                )
                bookmarks_batch.append(bookmark)
                if len(bookmarks_batch) >= batch_size:
                    await self.db_repo.bulk_insert_bookmarks(bookmarks_batch)
                    logger.debug(f"Вставлен батч закладок размером {len(bookmarks_batch)}")
                    bookmarks_batch = []
        if bookmarks_batch:
            await self.db_repo.bulk_insert_bookmarks(bookmarks_batch)
            logger.debug(f"Вставлен последний батч закладок размером {len(bookmarks_batch)}")
        logger.info("Закладки созданы.")

        logger.info(f"Генерация рецензий ({self.config.reviews_per_user} на пользователя)...")
        reviews_batch = []
        batch_size = 5000
        for user in users:
            reviewed_movie_ids = random.sample([str(movie.id) for movie in movies], k=min(self.config.reviews_per_user, len(movies)))
            for movie_id_str in reviewed_movie_ids:
                movie_id = uuid.UUID(movie_id_str)
                review = Review(
                    id=uuid.uuid4(),
                    movie_id=movie_id,
                    user_id=user.id,
                    text=f"Это рецензия пользователя {user.name} на фильм {movies[0].title}.",
                    created_at=datetime.utcnow() - timedelta(days=random.randint(0, 365))
                )
                reviews_batch.append(review)
                if len(reviews_batch) >= batch_size:
                    await self.db_repo.bulk_insert_reviews(reviews_batch)
                    logger.debug(f"Вставлен батч рецензий размером {len(reviews_batch)}")
                    reviews_batch = []
        if reviews_batch:
            await self.db_repo.bulk_insert_reviews(reviews_batch)
            logger.debug(f"Вставлен последний батч рецензий размером {len(reviews_batch)}")
        logger.info("Рецензии созданы.")

        logger.info("Генерация лайков к рецензиям...")
        review_cursor = self.db_repo.db["reviews"].find({}, {"_id": 1})
        review_ids = [str(doc["_id"]) async for doc in review_cursor]
        review_likes_batch = []
        batch_size = 10000
        for user in users:
            for review_id_str in review_ids:
                if random.random() < 0.1:
                    review_like = ReviewLike(
                        user_id=user.id,
                        review_id=review_id_str,
                        rating=random.randint(0, 10),
                        timestamp=datetime.utcnow() - timedelta(days=random.randint(0, 365))
                    )
                    review_likes_batch.append(review_like)
                    if len(review_likes_batch) >= batch_size:
                        await self.db_repo.bulk_insert_review_likes(review_likes_batch)
                        logger.debug(f"Вставлен батч лайков к рецензиям размером {len(review_likes_batch)}")
                        review_likes_batch = []
        if review_likes_batch:
            await self.db_repo.bulk_insert_review_likes(review_likes_batch)
            logger.debug(f"Вставлен последний батч лайков к рецензиям размером {len(review_likes_batch)}")
        logger.info("Лайки к рецензиям созданы.")
        logger.info("Генерация данных завершена.")
