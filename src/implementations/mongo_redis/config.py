from src.ugc_benchmark_core.config import AbstractBenchmarkConfig


class MongoRedisBenchmarkConfig(AbstractBenchmarkConfig):
    @property
    def num_users(self) -> int:
        return 1000

    @property
    def num_movies(self) -> int:
        return 500

    @property
    def likes_per_user(self) -> int:
        return 50

    @property
    def bookmarks_per_user(self) -> int:
        return 20

    @property
    def reviews_per_user(self) -> int:
        return 5

    @property
    def num_iterations_per_test(self) -> int:
        return 10

    @property
    def cache_warmup_enabled(self) -> bool:
        return True

    @property
    def run_static_read_tests(self) -> bool:
        return True

    @property
    def run_realtime_tests(self) -> bool:
        return True

    @property
    def mongodb_uri(self) -> str:
        return "mongodb://localhost:27017"

    @property
    def mongodb_db_name(self) -> str:
        return "ugc_benchmark_db"

    @property
    def redis_host(self) -> str:
        return "localhost"

    @property
    def redis_port(self) -> int:
        return 6379

    @property
    def redis_db(self) -> int:
        return 0
