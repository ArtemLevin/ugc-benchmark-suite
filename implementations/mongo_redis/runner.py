import datetime
import logging
import os
import json
from typing import Dict, Any, List
from implementations.mongo_redis.config import MongoRedisBenchmarkConfig
from implementations.mongo_redis.cache_connection import RedisCacheConnection
from implementations.mongo_redis.cache_repository import RedisCacheRepository
from implementations.mongo_redis.db_connection import MongoDbConnection
from implementations.mongo_redis.db_repository import MongoDbRepository
from implementations.mongo_redis.data_generator import MongoRedisDataGenerator
from ugc_benchmark_core.benchmark_runner import AbstractBenchmarkRunner

logger = logging.getLogger(__name__)


class MongoRedisBenchmarkRunner(AbstractBenchmarkRunner):
    def __init__(self, config: MongoRedisBenchmarkConfig):
        super().__init__(config)
        self.config: MongoRedisBenchmarkConfig = config
        self.results_file_path: str | None = None
        self.test_results: Dict[str, List[Dict[str, Any]]] = {
            "static_read_tests": [],
            "realtime_tests": []
        }
        self.summary_stats: Dict[str, Any] = {}

    async def _setup_dependencies(self):
        logger.info("Инициализация зависимостей для MongoDB + Redis...")
        self.db_connection = MongoDbConnection(
            uri=self.config.mongodb_uri,
            db_name=self.config.mongodb_db_name
        )
        await self.db_connection.connect()

        self.db_repo = MongoDbRepository(self.db_connection)

        self.cache_connection = RedisCacheConnection(
            host=self.config.redis_host,
            port=self.config.redis_port,
            db=self.config.redis_db
        )
        await self.cache_connection.connect()

        self.cache_repo = RedisCacheRepository(self.cache_connection)
        self.data_generator = MongoRedisDataGenerator(self.config, self.db_repo)
        logger.info("Зависимости инициализированы.")

    async def _teardown_dependencies(self):
        logger.info("Закрытие зависимостей...")
        if self.db_connection:
            await self.db_connection.close()
        if self.cache_connection:
            await self.cache_connection.close()
        logger.info("Зависимости закрыты.")
        await self.save_results_to_file()


    def collect_summary_stats(self):
        self.summary_stats = {
            "config": {
                "num_users": self.config.num_users,
                "num_movies": self.config.num_movies,
                "likes_per_user": self.config.likes_per_user,
            },
            "run_timestamp": datetime.datetime.now().isoformat(),
        }

    async def save_results_to_file(self):
        if not self.results_file_path:
            logger.warning("Путь к файлу результатов не задан. Результаты не будут сохранены.")
            return

        try:
            self.collect_summary_stats()

            results_data = {
                "summary": self.summary_stats,
                "static_read_tests": self.test_results["static_read_tests"],
                "realtime_tests": self.test_results["realtime_tests"]
            }

            if self.results_file_path.endswith('.json'):
                with open(self.results_file_path, 'w', encoding='utf-8') as f:
                    json.dump(results_data, f, indent=4, ensure_ascii=False)
            else:
                with open(self.results_file_path, 'w', encoding='utf-8') as f:
                    f.write("=== РЕЗУЛЬТАТЫ БЕНЧМАРКА ===\n\n")

                    f.write("--- Сводная статистика ---\n")
                    for key, value in self.summary_stats.items():
                        f.write(f"{key}: {value}\n")
                    f.write("\n")

                    f.write("--- Тесты статического чтения ---\n")
                    if self.test_results["static_read_tests"]:
                        for result in self.test_results["static_read_tests"]:
                            f.write(f"Тест: {result.get('test_name', 'N/A')}\n")
                            f.write(f"  Среднее время: {result.get('avg_time_ms', 'N/A')} ms\n")
                            f.write(f"  Минимальное время: {result.get('min_time_ms', 'N/A')} ms\n")
                            f.write(f"  Максимальное время: {result.get('max_time_ms', 'N/A')} ms\n")
                            f.write(f"  Итераций: {result.get('iterations', 'N/A')}\n")
                            f.write("\n")
                    else:
                        f.write("Нет данных\n\n")

                    f.write("--- Тесты реального времени ---\n")
                    if self.test_results["realtime_tests"]:
                        for result in self.test_results["realtime_tests"]:
                            f.write(f"Тест: {result.get('test_name', 'N/A')}\n")
                            f.write(f"  Среднее время: {result.get('avg_time_ms', 'N/A')} ms\n")
                            f.write(f"  Минимальное время: {result.get('min_time_ms', 'N/A')} ms\n")
                            f.write(f"  Максимальное время: {result.get('max_time_ms', 'N/A')} ms\n")
                            f.write(f"  Итераций: {result.get('iterations', 'N/A')}\n")
                            f.write("\n")
                    else:
                        f.write("Нет данных\n\n")

            logger.info(f"Результаты бенчмарка успешно сохранены в файл: {self.results_file_path}")

        except Exception as e:
            logger.error(f"Ошибка при сохранении результатов в файл {self.results_file_path}: {e}")
