import asyncpg
import logging
import uuid
from typing import List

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


class PostgresRepository(AbstractDatabaseRepository):
    def __init__(self, connection):
        self.connection = connection

    async def create_tables(self):
        async with self.connection.pool.acquire() as conn:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id UUID PRIMARY KEY,
                    name VARCHAR(255)
                )
            """)

            await conn.execute("""
                CREATE TABLE IF NOT EXISTS movies (
                    id UUID PRIMARY KEY,
                    title VARCHAR(255),
                    release_year INTEGER
                )
            """)

            await conn.execute("""
                CREATE TABLE IF NOT EXISTS likes (
                    user_id UUID,
                    movie_id UUID,
                    rating INTEGER,
                    created_at TIMESTAMP DEFAULT NOW(),
                    PRIMARY KEY (user_id, movie_id)
                )
            """)

            await conn.execute("""
                CREATE TABLE IF NOT EXISTS reviews (
                    id UUID PRIMARY KEY,
                    user_id UUID,
                    movie_id UUID,
                    title VARCHAR(200), -- Добавлено поле title
                    content TEXT,       -- Добавлено поле content
                    rating INTEGER,     -- Добавлено поле rating
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)

            await conn.execute("""
                CREATE TABLE IF NOT EXISTS review_likes (
                    user_id UUID,
                    review_id UUID,
                    rating INTEGER,     -- Добавлено поле rating
                    created_at TIMESTAMP DEFAULT NOW(),
                    PRIMARY KEY (user_id, review_id)
                )
            """)

            await conn.execute("""
                CREATE TABLE IF NOT EXISTS bookmarks (
                    user_id UUID,
                    movie_id UUID,
                    created_at TIMESTAMP DEFAULT NOW(),
                    PRIMARY KEY (user_id, movie_id)
                )
            """)

    async def create_user(self, user: User) -> User:
        async with self.connection.pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO users (id, name) VALUES ($1, $2)",
                user.id, user.name
            )
            return user

    async def bulk_insert_users(self, users: List[User]):
        if not users:
            return

        async with self.connection.pool.acquire() as conn:
            await conn.executemany(
                "INSERT INTO users (id, name) VALUES ($1, $2)",
                [(user.id, user.name) for user in users]
            )

    async def bulk_insert_movies(self, movies: List[Movie]):
        if not movies:
            return

        async with self.connection.pool.acquire() as conn:
            await conn.executemany(
                "INSERT INTO movies (id, title, release_year) VALUES ($1, $2, $3)",
                [(movie.id, movie.title, 2020) for movie in movies] # release_year может быть заглушкой, если не используется
            )

    async def bulk_insert_likes(self, likes: List[Like]):
        if not likes:
            return

        async with self.connection.pool.acquire() as conn:
            await conn.executemany(
                """INSERT INTO likes (user_id, movie_id, rating, created_at)
                   VALUES ($1, $2, $3, $4)
                   ON CONFLICT (user_id, movie_id)
                   DO UPDATE SET rating = EXCLUDED.rating, created_at = EXCLUDED.created_at""",
                [(like.user_id, like.movie_id, like.rating, like.timestamp) for like in likes]
            )

    async def bulk_insert_bookmarks(self, bookmarks: List[Bookmark]):
        if not bookmarks:
            return

        async with self.connection.pool.acquire() as conn:
            await conn.executemany(
                """INSERT INTO bookmarks (user_id, movie_id, created_at)
                   VALUES ($1, $2, $3)
                   ON CONFLICT (user_id, movie_id)
                   DO NOTHING""",
                [(bookmark.user_id, bookmark.movie_id, bookmark.timestamp) for bookmark in bookmarks]
            )

    async def bulk_insert_reviews(self, reviews: List[Review]):
        if not reviews:
            return
        async with self.connection.pool.acquire() as conn:
            await conn.executemany(
                """INSERT INTO reviews (id, user_id, movie_id, title, content, rating, created_at)
                   VALUES ($1, $2, $3, $4, $5, $6, $7)""",
                [(r.id, r.user_id, r.movie_id, r.title, r.content, r.rating, r.created_at) for r in reviews]
            )

    async def bulk_insert_review_likes(self, review_likes: List[ReviewLike]):
        if not review_likes:
            return
        async with self.connection.pool.acquire() as conn:
            await conn.executemany(
                """INSERT INTO review_likes (user_id, review_id, rating, created_at)
                   VALUES ($1, $2, $3, $4)
                   ON CONFLICT (user_id, review_id)
                   DO UPDATE SET rating = EXCLUDED.rating, created_at = EXCLUDED.created_at""",
                [(rl.user_id, rl.review_id, rl.rating, rl.timestamp) for rl in review_likes]
            )

    async def get_random_user_id(self) -> uuid.UUID | None:
        async with self.connection.pool.acquire() as conn:
            row = await conn.fetchrow("SELECT id FROM users ORDER BY RANDOM() LIMIT 1")
            return uuid.UUID(row['id']) if row else None

    async def get_random_movie_id(self) -> uuid.UUID | None:
        async with self.connection.pool.acquire() as conn:
            row = await conn.fetchrow("SELECT id FROM movies ORDER BY RANDOM() LIMIT 1")
            return uuid.UUID(row['id']) if row else None

    async def add_or_update_like(self, like: Like) -> Like:
        async with self.connection.pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO likes (user_id, movie_id, rating, created_at)
                   VALUES ($1, $2, $3, $4)
                   ON CONFLICT (user_id, movie_id)
                   DO UPDATE SET rating = EXCLUDED.rating, created_at = EXCLUDED.created_at""",
                like.user_id, like.movie_id, like.rating, like.timestamp
            )
            return like

    async def remove_like(self, user_id: uuid.UUID, movie_id: uuid.UUID) -> bool:
        async with self.connection.pool.acquire() as conn:
            result = await conn.execute(
                "DELETE FROM likes WHERE user_id = $1 AND movie_id = $2",
                user_id, movie_id
            )
            return result == "DELETE 1"

    async def get_movie_stats(self, movie_id: uuid.UUID) -> MovieStats:
        async with self.connection.pool.acquire() as conn:
            row = await conn.fetchrow(
                """SELECT
                    COUNT(CASE WHEN rating > 5 THEN 1 END) as total_likes,
                    COUNT(CASE WHEN rating <= 5 THEN 1 END) as total_dislikes,
                    AVG(rating) as avg_rating,
                    COUNT(*) as total_reviews -- В данном контексте это общее количество лайков/дизлайков, а не рецензий
                   FROM likes
                   WHERE movie_id = $1""",
                movie_id
            )

            if row:
                return MovieStats(
                    total_likes=row['total_likes'] or 0,
                    total_dislikes=row['total_dislikes'] or 0,
                    avg_rating=float(row['avg_rating']) if row['avg_rating'] else None,
                    total_reviews=row['total_reviews'] or 0
                )
            return MovieStats()

    async def create_review(self, review: Review) -> Review:
        async with self.connection.pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO reviews (id, user_id, movie_id, title, content, rating, created_at)
                   VALUES ($1, $2, $3, $4, $5, $6, $7)""",
                review.id, review.user_id, review.movie_id, review.title, review.content, review.rating, review.created_at
            )
            return review

    async def add_or_update_review_like(self, review_like: ReviewLike) -> ReviewLike:
        async with self.connection.pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO review_likes (user_id, review_id, rating, created_at)
                   VALUES ($1, $2, $3, $4)
                   ON CONFLICT (user_id, review_id)
                   DO UPDATE SET rating = EXCLUDED.rating, created_at = EXCLUDED.created_at""",
                review_like.user_id, review_like.review_id, review_like.rating, review_like.timestamp
            )
            return review_like

    async def remove_review_like(self, user_id: uuid.UUID, review_id: uuid.UUID) -> bool:
        async with self.connection.pool.acquire() as conn:
            result = await conn.execute(
                "DELETE FROM review_likes WHERE user_id = $1 AND review_id = $2",
                user_id, review_id
            )
            return result == "DELETE 1"

    async def get_review_stats(self, review_id: uuid.UUID) -> ReviewStats:
        async with self.connection.pool.acquire() as conn:
            row = await conn.fetchrow(
                """SELECT
                    COUNT(CASE WHEN rating > 5 THEN 1 END) as total_likes,
                    COUNT(CASE WHEN rating <= 5 THEN 1 END) as total_dislikes,
                    AVG(rating) as avg_rating,
                    COUNT(*) as total_ratings
                   FROM review_likes
                   WHERE review_id = $1""",
                review_id
            )
            if row:
                return ReviewStats(
                    total_likes=row['total_likes'] or 0,
                    total_dislikes=row['total_dislikes'] or 0,
                    avg_rating=float(row['avg_rating']) if row['avg_rating'] else None,
                    total_ratings=row['total_ratings'] or 0
                )
            return ReviewStats()

    async def add_bookmark(self, bookmark: Bookmark) -> bool:
        async with self.connection.pool.acquire() as conn:
            try:
                await conn.execute(
                    """INSERT INTO bookmarks (user_id, movie_id, created_at)
                       VALUES ($1, $2, $3)
                       ON CONFLICT (user_id, movie_id) DO NOTHING""",
                    bookmark.user_id, bookmark.movie_id, bookmark.timestamp
                )
                return True
            except asyncpg.exceptions.UniqueViolationError: # Если уже существует
                return False
            except Exception as e:
                logger.error(f"Ошибка при добавлении закладки: {e}")
                return False

    async def remove_bookmark(self, user_id: uuid.UUID, movie_id: uuid.UUID) -> bool:
        async with self.connection.pool.acquire() as conn:
            result = await conn.execute(
                "DELETE FROM bookmarks WHERE user_id = $1 AND movie_id = $2",
                user_id, movie_id
            )
            return result == "DELETE 1"

    async def get_all_review_ids(self) -> List[uuid.UUID]:
        async with self.connection.pool.acquire() as conn:
            rows = await conn.fetch("SELECT id FROM reviews")
            return [uuid.UUID(row['id']) for row in rows]

    async def clear_all_data(self):
        async with self.connection.pool.acquire() as conn:
            await conn.execute("TRUNCATE TABLE likes, bookmarks, reviews, review_likes, users, movies RESTART IDENTITY CASCADE;")
            logger.info("Все данные в БД очищены.")