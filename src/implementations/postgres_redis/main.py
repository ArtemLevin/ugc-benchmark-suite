
import asyncio
import logging
from src.ugc_benchmark_core.benchmark_runner import AbstractBenchmarkRunner
from config import PostgresRedisBenchmarkConfig
from db_connection import PostgresConnection
from db_repository import PostgresRepository
from cache_connection import RedisConnection
from cache_repository import RedisRepository
from data_generator import PostgresRedisDataGenerator

from logger import setup_logger

setup_logger()

logger = logging.getLogger(__name__)


class ConcreteBenchmarkRunner(AbstractBenchmarkRunner):
    def __init__(self, config: PostgresRedisBenchmarkConfig):
        super().__init__(config)

    async def _setup_dependencies(self):
        self.db_connection = PostgresConnection(self.config)
        await self.db_connection.connect()

        self.db_repo = PostgresRepository(self.db_connection)

        self.cache_connection = RedisConnection(self.config)
        await self.cache_connection.connect()

        self.cache_repo = RedisRepository(self.cache_connection)

        self.data_generator = PostgresRedisDataGenerator(self.config, self.db_repo)

    async def _teardown(self):
        await self.db_connection.close()
        await self.cache_connection.close()


async def main():
    config = PostgresRedisBenchmarkConfig()
    runner = ConcreteBenchmarkRunner(config)
    await runner.run()


if __name__ == "__main__":
    asyncio.run(main())