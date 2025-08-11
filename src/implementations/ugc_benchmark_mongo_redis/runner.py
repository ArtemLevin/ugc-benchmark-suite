import os

from cache import RedisCacheConnection, RedisCacheRepository
from data_generator import MongoDataGenerator
from database import MongoConnection, MongoRepository
from dotenv import load_dotenv

from ugc_benchmark_core.benchmark_runner import AbstractBenchmarkRunner

load_dotenv()


class BenchmarkRunner(AbstractBenchmarkRunner):
    async def _setup_dependencies(self):
        self.db_connection = MongoConnection(
            user=os.getenv("MONGO_USER"),
            password=os.getenv("MONGO_PASSWORD"),
            host=os.getenv("MONGO_HOST"),
            port=os.getenv("MONGO_PORT"),
            db_name=os.getenv("MONGO_DB"),
        )
        self.db_repo = MongoRepository(self.db_connection)
        self.cache_connection = RedisCacheConnection()
        self.cache_repo = RedisCacheRepository(self.cache_connection)
        self.data_generator = MongoDataGenerator(
            self.config, self.db_repo, int(os.getenv("BATCH_SIZE"))
        )
