
from src.ugc_benchmark_core.database import AbstractDatabaseRepository, User, Like, MovieStats
import asyncpg
import logging

logger = logging.getLogger(__name__)


class PostgresRepository(AbstractDatabaseRepository):
    """
    PostgreSQL repository implementation.

    Table structures:
    - users: id UUID PRIMARY KEY, name VARCHAR(255)
    - movies: id UUID PRIMARY KEY, title VARCHAR(255), release_year INTEGER
    - likes: user_id UUID, movie_id UUID, rating INTEGER, created_at TIMESTAMP
      (Primary key: user_id, movie_id)
    - reviews: id UUID PRIMARY KEY, user_id UUID, movie_id UUID, text TEXT, created_at TIMESTAMP
    - review_likes: user_id UUID, review_id UUID, created_at TIMESTAMP
      (Primary key: user_id, review_id)
    - bookmarks: user_id UUID, movie_id UUID, created_at TIMESTAMP
      (Primary key: user_id, movie_id)
    """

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
                    text TEXT,
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)

            await conn.execute("""
                CREATE TABLE IF NOT EXISTS review_likes (
                    user_id UUID,
                    review_id UUID,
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

    async def create_user(self, user: User):
        async with self.connection.pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO users (id, name) VALUES ($1, $2)",
                user.id, user.name
            )

    async def bulk_insert_users(self, users):
        if not users:
            return

        async with self.connection.pool.acquire() as conn:
            await conn.executemany(
                "INSERT INTO users (id, name) VALUES ($1, $2)",
                [(user.id, user.name) for user in users]
            )

    async def bulk_insert_movies(self, movies):
        if not movies:
            return

        async with self.connection.pool.acquire() as conn:
            await conn.executemany(
                "INSERT INTO movies (id, title, release_year) VALUES ($1, $2, $3)",
                [(movie.id, movie.title, movie.release_year) for movie in movies]
            )

    async def bulk_insert_likes(self, likes):
        if not likes:
            return

        async with self.connection.pool.acquire() as conn:
            await conn.executemany(
                """INSERT INTO likes (user_id, movie_id, rating) 
                   VALUES ($1, $2, $3)
                   ON CONFLICT (user_id, movie_id) 
                   DO UPDATE SET rating = EXCLUDED.rating""",
                [(like.user_id, like.movie_id, like.rating) for like in likes]
            )

    async def bulk_insert_bookmarks(self, bookmarks):
        if not bookmarks:
            return

        async with self.connection.pool.acquire() as conn:
            await conn.executemany(
                """INSERT INTO bookmarks (user_id, movie_id) 
                   VALUES ($1, $2)
                   ON CONFLICT (user_id, movie_id) 
                   DO NOTHING""",
                [(bookmark.user_id, bookmark.movie_id) for bookmark in bookmarks]
            )

    async def get_random_user_id(self):
        async with self.connection.pool.acquire() as conn:
            row = await conn.fetchrow("SELECT id FROM users ORDER BY RANDOM() LIMIT 1")
            return row['id'] if row else None

    async def get_random_movie_id(self):
        async with self.connection.pool.acquire() as conn:
            row = await conn.fetchrow("SELECT id FROM movies ORDER BY RANDOM() LIMIT 1")
            return row['id'] if row else None

    async def add_or_update_like(self, like: Like):
        async with self.connection.pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO likes (user_id, movie_id, rating) 
                   VALUES ($1, $2, $3)
                   ON CONFLICT (user_id, movie_id) 
                   DO UPDATE SET rating = EXCLUDED.rating""",
                like.user_id, like.movie_id, like.rating
            )

    async def get_user_likes(self, user_id):
        async with self.connection.pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT movie_id, rating FROM likes WHERE user_id = $1",
                user_id
            )
            return [Like(user_id=user_id, movie_id=row['movie_id'], rating=row['rating']) for row in rows]

    async def get_movie_stats(self, movie_id):
        async with self.connection.pool.acquire() as conn:
            row = await conn.fetchrow(
                """SELECT 
                    COUNT(CASE WHEN rating > 5 THEN 1 END) as likes,
                    COUNT(CASE WHEN rating <= 5 THEN 1 END) as dislikes,
                    AVG(rating) as average_rating
                   FROM likes 
                   WHERE movie_id = $1""",
                movie_id
            )

            if row:
                return MovieStats(
                    movie_id=movie_id,
                    likes=row['likes'] or 0,
                    dislikes=row['dislikes'] or 0,
                    average_rating=float(row['average_rating']) if row['average_rating'] else 0.0
                )
            return MovieStats(movie_id=movie_id, likes=0, dislikes=0, average_rating=0.0)

    async def warmup_data_check(self):
        async with self.connection.pool.acquire() as conn:
            user_count = await conn.fetchval("SELECT COUNT(*) FROM users")
            movie_count = await conn.fetchval("SELECT COUNT(*) FROM movies")
            like_count = await conn.fetchval("SELECT COUNT(*) FROM likes")
            return user_count, movie_count, like_count