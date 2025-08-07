
from src.ugc_benchmark_core.data_generator import AbstractDataGenerator
from src.ugc_benchmark_core.entities import User, Movie, Like, Bookmark
import uuid
import random
import logging

logger = logging.getLogger(__name__)


class PostgresRedisDataGenerator(AbstractDataGenerator):
    def __init__(self, config, db_repo):
        self.config = config
        self.db_repo = db_repo

    async def generate(self):
        logger.info("Checking existing data...")
        user_count, movie_count, like_count = await self.db_repo.warmup_data_check()

        if user_count > 0 and not self.config.force_regenerate:
            logger.info(
                f"Found existing data ({user_count} users, {movie_count} movies, {like_count} likes). Skipping generation.")
            return

        if self.config.force_regenerate:
            logger.info("Force regeneration enabled. Clearing existing data...")

        logger.info("Generating benchmark data...")

        await self.db_repo.create_tables()

        logger.info(f"Generating {self.config.num_users} users...")
        users = [
            User(id=str(uuid.uuid4()), name=f"User {i}")
            for i in range(self.config.num_users)
        ]
        await self.db_repo.bulk_insert_users(users)

        logger.info(f"Generating {self.config.num_movies} movies...")
        movies = [
            Movie(id=str(uuid.uuid4()), title=f"Movie {i}", release_year=2020 + (i % 3))
            for i in range(self.config.num_movies)
        ]
        await self.db_repo.bulk_insert_movies(movies)

        logger.info(f"Generating likes ({self.config.likes_per_user} per user)...")
        likes = []
        for user in users:
            liked_movies = random.sample(movies, min(self.config.likes_per_user, len(movies)))
            for movie in liked_movies:
                likes.append(Like(
                    user_id=user.id,
                    movie_id=movie.id,
                    rating=random.randint(1, 10)
                ))

        batch_size = 1000
        for i in range(0, len(likes), batch_size):
            batch = likes[i:i + batch_size]
            await self.db_repo.bulk_insert_likes(batch)
            logger.info(f"Inserted {min(i + batch_size, len(likes))}/{len(likes)} likes")

        logger.info("Generating bookmarks...")
        bookmarked_users = random.sample(users, max(1, int(0.2 * len(users))))
        bookmarks = []
        for user in bookmarked_users:
            bookmarked_movies = random.sample(movies, min(10, len(movies)))
            for movie in bookmarked_movies:
                bookmarks.append(Bookmark(
                    user_id=user.id,
                    movie_id=movie.id
                ))

        for i in range(0, len(bookmarks), batch_size):
            batch = bookmarks[i:i + batch_size]
            await self.db_repo.bulk_insert_bookmarks(batch)
            logger.info(f"Inserted {min(i + batch_size, len(bookmarks))}/{len(bookmarks)} bookmarks")

        logger.info("Data generation completed")