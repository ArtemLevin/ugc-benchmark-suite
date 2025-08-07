import os

from src.ugc_benchmark_core.config import AbstractBenchmarkConfig

class PostgresRedisBenchmarkConfig(AbstractBenchmarkConfig):
    """
    Конфигурация бенчмарка для связки PostgreSQL + Redis.
    Параметры берутся из переменных окружения или используются значения по умолчанию.
    """

    @property
    def num_users(self) -> int:
        return int(os.getenv('NUM_USERS', 1000))

    @property
    def num_movies(self) -> int:
        return int(os.getenv('NUM_MOVIES', 500))

    @property
    def likes_per_user(self) -> int:
        return int(os.getenv('LIKES_PER_USER', 50))

    @property
    def bookmarks_per_user(self) -> int:
        return int(os.getenv('BOOKMARKS_PER_USER', 20))

    @property
    def reviews_per_user(self) -> int:
        return int(os.getenv('REVIEWS_PER_USER', 5))

    @property
    def num_iterations_per_test(self) -> int:
        return int(os.getenv('NUM_ITERATIONS_PER_TEST', 10))

    @property
    def cache_warmup_enabled(self) -> bool:
        return os.getenv('CACHE_WARMUP_ENABLED', 'true').lower() == 'true'

    @property
    def run_static_read_tests(self) -> bool:
        return os.getenv('RUN_STATIC_READ_TESTS', 'true').lower() == 'true'

    @property
    def run_realtime_tests(self) -> bool:
        return os.getenv('RUN_REALTIME_TESTS', 'true').lower() == 'true'

    @property
    def force_regenerate(self) -> bool:
        return os.getenv('FORCE_REGENERATE', 'false').lower() == 'true'

    @property
    def postgres_host(self) -> str:
        return os.getenv('POSTGRES_HOST', 'localhost')

    @property
    def postgres_port(self) -> int:
        return int(os.getenv('POSTGRES_PORT', 5432))

    @property
    def postgres_db(self) -> str:
        return os.getenv('POSTGRES_DB', 'benchmark_db')

    @property
    def postgres_user(self) -> str:
        return os.getenv('POSTGRES_USER', 'benchmark_user')

    @property
    def postgres_password(self) -> str:
        return os.getenv('POSTGRES_PASSWORD', 'benchmark_password')

    @property
    def redis_host(self) -> str:
        return os.getenv('REDIS_HOST', 'localhost')

    @property
    def redis_port(self) -> int:
        return int(os.getenv('REDIS_PORT', 6379))

    @property
    def redis_db(self) -> int:
        return int(os.getenv('REDIS_DB', 0))
