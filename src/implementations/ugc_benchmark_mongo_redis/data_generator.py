import random
from datetime import datetime
from uuid import uuid4

from config import BenchmarkConfig
from database import MongoRepository
from faker import Faker
from tqdm.auto import tqdm

from ugc_benchmark_core.data_generator import AbstractDataGenerator
from ugc_benchmark_core.entities import Bookmark, Like, Movie, Review, ReviewLike, User
from ugc_benchmark_core.logger import setup_logger

fake = Faker("ru_RU")
logger = setup_logger(__name__)


class MongoDataGenerator(AbstractDataGenerator):
    def __init__(
        self,
        config: BenchmarkConfig,
        db_repo: MongoRepository,
        batch_size: int = 10000,
    ) -> None:
        self.config = config
        self.db_repo = db_repo
        self.batch_size = batch_size

    async def generate(self):
        """
        Генерирует и вставляет тестовые данные в БД
        в соответствии с конфигурацией.
        """

        logger.info("Начало загрузки пользователей")

        for _ in tqdm(
            range(0, self.config.num_users, self.batch_size), desc="Users", unit="batch"
        ):
            batch = [
                User(id=str(uuid4()), name=fake.name())
                for _ in range(min(self.batch_size, self.config.num_users))
            ]
            await self.db_repo.bulk_insert_users(batch)

        logger.info("Пользователи загружены")

        logger.info("Начало загрузки фильмов")

        for _ in tqdm(
            range(0, self.config.num_movies, self.batch_size),
            desc="Movies",
            unit="batch",
        ):
            batch = [
                Movie(id=str(uuid4()), title=fake.catch_phrase())
                for _ in range(min(self.batch_size, self.config.num_movies))
            ]
            await self.db_repo.bulk_insert_movies(batch)

        logger.info("Фильмы загружены")

        logger.info("Получаем ID фильмов")
        movie_docs = await self.db_repo.db.movies.find({}, {"_id": 1}).to_list()
        movie_ids = [doc["_id"] for doc in movie_docs]

        logger.info("Получаем ID пользователей")
        user_docs = await self.db_repo.db.users.find({}, {"_id": 1}).to_list()
        user_ids = [doc["_id"] for doc in user_docs]

        logger.info("Создаем пользовательскую активность")

        for user_id in tqdm(user_ids, desc="User Activity", unit="user"):
            # --- Likes ---
            liked_movies = random.sample(
                movie_ids, min(self.config.likes_per_user, len(movie_ids))
            )
            likes = [
                Like(
                    user_id=user_id,
                    movie_id=movie_id,
                    rating=fake.random_int(min=1, max=10),
                    timestamp=datetime.now(),
                )
                for movie_id in liked_movies
            ]
            await self.db_repo.bulk_insert_likes(likes)

            # --- Bookmarks ---
            bookmarked_movies = random.sample(
                movie_ids, min(self.config.bookmarks_per_user, len(movie_ids))
            )
            bookmarks = [
                Bookmark(user_id=user_id, movie_id=movie_id, timestamp=datetime.now())
                for movie_id in bookmarked_movies
            ]
            await self.db_repo.bulk_insert_bookmarks(bookmarks)

            # --- Reviews и ReviewLikes ---
            reviews = []
            review_likes = []
            for _ in range(self.config.reviews_per_user):
                movie_id = random.choice(movie_ids)
                review_id = str(uuid4())
                review = Review(
                    id=review_id,
                    movie_id=movie_id,
                    user_id=user_id,
                    text=fake.text(),
                    created_at=datetime.now(),
                )
                reviews.append(review)
                review_likes.append(
                    ReviewLike(
                        user_id=user_id,
                        review_id=review_id,
                        rating=random.randint(0, 10),
                        timestamp=datetime.now(),
                    )
                )

            await self.db_repo.bulk_insert_reviews(reviews)
            await self.db_repo.bulk_insert_review_likes(review_likes)

        logger.info("Генерация данных завершена.")
