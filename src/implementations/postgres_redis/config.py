import os

from src.ugc_benchmark_core.config import AbstractBenchmarkConfig


class PostgresRedisBenchmarkConfig(AbstractBenchmarkConfig):
    def __init__(self):
        self.num_users = int(os.getenv('NUM_USERS', 1000))
        self.num_movies = int(os.getenv('NUM_MOVIES', 100))
        self.likes_per_user = int(os.getenv('LIKES_PER_USER', 50))
        self.num_iterations_per_test = int(os.getenv('NUM_ITERATIONS_PER_TEST', 10))
        self.cache_warmup_enabled = os.getenv('CACHE_WARMUP_ENABLED', 'true').lower() == 'true'
        self.run_static_read_tests = os.getenv('RUN_STATIC_READ_TESTS', 'true').lower() == 'true'
        self.run_realtime_tests = os.getenv('RUN_REALTIME_TESTS', 'true').lower() == 'true'
        self.force_regenerate = os.getenv('FORCE_REGENERATE', 'false').lower() == 'true'

        self.postgres_host = os.getenv('POSTGRES_HOST', 'localhost')
        self.postgres_port = int(os.getenv('POSTGRES_PORT', 5432))
        self.postgres_db = os.getenv('POSTGRES_DB', 'benchmark_db')
        self.postgres_user = os.getenv('POSTGRES_USER', 'benchmark_user')
        self.postgres_password = os.getenv('POSTGRES_PASSWORD', 'benchmark_password')

        self.redis_host = os.getenv('REDIS_HOST', 'localhost')
        self.redis_port = int(os.getenv('REDIS_PORT', 6379))
        self.redis_db = int(os.getenv('REDIS_DB', 0))