from pathlib import Path
import yaml

from ugc_benchmark_core import root_dir
from ugc_benchmark_core.config import AbstractBenchmarkConfig


class BenchmarkConfig(AbstractBenchmarkConfig):
    def __init__(
        self,
        num_users: int,
        num_movies: int,
        likes_per_user: int,
        bookmarks_per_user: int,
        reviews_per_user: int,
        num_iterations_per_test: int,
        cache_warmup_enabled: bool,
        run_static_read_tests: bool,
        run_realtime_tests: bool,
    ):
        self._num_users = num_users
        self._num_movies = num_movies
        self._likes_per_user = likes_per_user
        self._bookmarks_per_user = bookmarks_per_user
        self._reviews_per_user = reviews_per_user
        self._num_iterations_per_test = num_iterations_per_test
        self._cache_warmup_enabled = cache_warmup_enabled
        self._run_static_read_tests = run_static_read_tests
        self._run_realtime_tests = run_realtime_tests

    @classmethod
    def from_yaml(cls, path: str | Path) -> "BenchmarkConfig":
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return cls(**data)
    
    # --- Параметры генерации данных ---
    @property
    def num_users(self) -> int:
        return self._num_users

    @property
    def num_movies(self) -> int:
        return self._num_movies

    @property
    def likes_per_user(self) -> int:
        return self._likes_per_user

    @property
    def bookmarks_per_user(self) -> int:
        return self._bookmarks_per_user

    @property
    def reviews_per_user(self) -> int:
        return self._reviews_per_user

    # --- Параметры тестирования ---
    @property
    def num_iterations_per_test(self) -> int:
        return self._num_iterations_per_test

    @property
    def cache_warmup_enabled(self) -> bool:
        return self._cache_warmup_enabled

    # --- Сценарии тестирования ---
    @property
    def run_static_read_tests(self) -> bool:
        return self._run_static_read_tests

    @property
    def run_realtime_tests(self) -> bool:
        return self._run_realtime_tests


config = BenchmarkConfig.from_yaml(root_dir / "config.yml")
