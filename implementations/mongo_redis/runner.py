import logging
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

    async def _setup_dependencies(self):
        """Инициализация всех зависимостей."""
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
        """Закрытие всех зависимостей."""
        logger.info("Закрытие зависимостей...")
        if self.db_connection:
            await self.db_connection.close()
        if self.cache_connection:
            await self.cache_connection.close()
        logger.info("Зависимости закрыты.")
