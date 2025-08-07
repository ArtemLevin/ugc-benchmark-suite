import logging
import random
import uuid
from datetime import datetime, timedelta
from typing import Dict

from src.ugc_benchmark_core.config import AbstractBenchmarkConfig
from src.ugc_benchmark_core.data_generator import AbstractDataGenerator
from src.ugc_benchmark_core.entities import Bookmark, Like, Movie, Review, ReviewLike, User

logger = logging.getLogger(__name__)

class PostgresRedisDataGenerator(AbstractDataGenerator):
    def __init__(self, config: AbstractBenchmarkConfig, db_repo):
        super().__init__(config, db_repo)
        self.db_repo = db_repo

    async def generate(self):  # noqa: C901
        logger.info("Начало генерации данных...")

        # 1. Всегда создаем таблицы в начале, если они не существуют
        logger.info("Создание таблиц в базе данных...")
        await self.db_repo.create_tables()
        logger.info("Таблицы созданы или уже существуют.")

        # 2. Затем проверяем наличие данных
        logger.info("Проверка существующих данных...")
        user_count, movie_count, like_count = await self.db_repo.warmup_data_check()

        if user_count > 0 and not self.config.force_regenerate:
            logger.info(
                f"Найдены существующие данные ({user_count} пользователей, {movie_count} фильмов, {like_count} лайков). Пропускаем генерацию."
            )
            logger.info("Генерация данных завершена.")
            return

        if self.config.force_regenerate:
            logger.info("Включена принудительная регенерация. Очистка существующих данных...")

        logger.info("Генерация данных бенчмарка...")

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
        movie_dict: Dict[str, Movie] = {str(movie.id): movie for movie in movies}
        await self.db_repo.bulk_insert_movies(movies)
        logger.info("Фильмы созданы.")

        logger.info(
            f"Генерация лайков ({self.config.likes_per_user} на пользователя)..."
        )
        likes_batch = []
        batch_size = 10000
        for user in users:
            liked_movie_ids = random.sample(
                list(movie_dict.keys()), k=min(self.config.likes_per_user, len(movies))
            )
            for movie_id_str in liked_movie_ids:
                movie_id = uuid.UUID(movie_id_str)
                like = Like(
                    user_id=user.id,
                    movie_id=movie_id,
                    rating=random.randint(0, 10),
                    timestamp=datetime.utcnow()
                    - timedelta(days=random.randint(0, 365)),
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

        logger.info(
            f"Генерация закладок ({self.config.bookmarks_per_user} на пользователя)..."
        )
        bookmarks_batch = []
        batch_size = 10000
        for user in users:
            bookmarked_movie_ids = random.sample(
                list(movie_dict.keys()),
                k=min(self.config.bookmarks_per_user, len(movies)),
            )
            for movie_id_str in bookmarked_movie_ids:
                movie_id = uuid.UUID(movie_id_str)
                bookmark = Bookmark(
                    user_id=user.id,
                    movie_id=movie_id,
                    timestamp=datetime.utcnow()
                    - timedelta(days=random.randint(0, 365)),
                )
                bookmarks_batch.append(bookmark)
                if len(bookmarks_batch) >= batch_size:
                    await self.db_repo.bulk_insert_bookmarks(bookmarks_batch)
                    logger.debug(
                        f"Вставлен батч закладок размером {len(bookmarks_batch)}"
                    )
                    bookmarks_batch = []
        if bookmarks_batch:
            await self.db_repo.bulk_insert_bookmarks(bookmarks_batch)
            logger.debug(
                f"Вставлен последний батч закладок размером {len(bookmarks_batch)}"
            )
        logger.info("Закладки созданы.")

        logger.info(
            f"Генерация рецензий ({self.config.reviews_per_user} на пользователя)..."
        )
        reviews_batch = []
        batch_size = 5000
        for user in users:
            num_reviews_to_generate = min(self.config.reviews_per_user, len(movies))
            if num_reviews_to_generate == 0:
                continue
            reviewed_movie_ids = random.sample(
                list(movie_dict.keys()), k=num_reviews_to_generate
            )
            for movie_id_str in reviewed_movie_ids:
                movie_id = uuid.UUID(movie_id_str)
                movie_obj = movie_dict[movie_id_str]
                review = Review(
                    id=uuid.uuid4(),
                    movie_id=movie_id,
                    user_id=user.id,
                    title=f"Review for {movie_obj.title}",
                    content=f"Это рецензия пользователя {user.name} на фильм {movie_obj.title}.",
                    created_at=datetime.utcnow()
                    - timedelta(days=random.randint(0, 365)),
                )
                reviews_batch.append(review)
                if len(reviews_batch) >= batch_size:
                    await self.db_repo.bulk_insert_reviews(reviews_batch)
                    logger.debug(
                        f"Вставлен батч рецензий размером {len(reviews_batch)}"
                    )
                    reviews_batch = []
        if reviews_batch:
            await self.db_repo.bulk_insert_reviews(reviews_batch)
            logger.debug(
                f"Вставлен последний батч рецензий размером {len(reviews_batch)}"
            )
        logger.info("Рецензии созданы.")

        logger.info("Генерация лайков к рецензиям...")
        review_ids_from_db = await self.db_repo.get_all_review_ids()

        if not review_ids_from_db:
            logger.info("Нет рецензий для генерации лайков.")
            logger.info("Генерация данных завершена.")
            return

        review_likes_batch = []
        batch_size = 10000
        total_likes_to_generate = (
            len(users) * len(review_ids_from_db) // 10
        )
        likes_generated = 0

        while likes_generated < total_likes_to_generate and review_ids_from_db:
            user = random.choice(users)
            review_id = random.choice(review_ids_from_db)


            review_like = ReviewLike(
                user_id=user.id,
                review_id=review_id,
                rating=random.randint(0, 10),
                timestamp=datetime.utcnow() - timedelta(days=random.randint(0, 365)),
            )
            review_likes_batch.append(review_like)
            likes_generated += 1

            if len(review_likes_batch) >= batch_size:
                await self.db_repo.bulk_insert_review_likes(review_likes_batch)
                logger.debug(
                    f"Вставлен батч лайков "
                    f"к рецензиям размером {len(review_likes_batch)}"
                )
                review_likes_batch = []

        if review_likes_batch:
            await self.db_repo.bulk_insert_review_likes(review_likes_batch)
            logger.debug(
                f"Вставлен последний батч лайков "
                f"к рецензиям размером {len(review_likes_batch)}"
            )
        logger.info("Лайки к рецензиям созданы.")

        logger.info("Генерация данных завершена.")
