
import asyncpg
import logging

from src.ugc_benchmark_core.database import AbstractDatabaseConnection

logger = logging.getLogger(__name__)


class PostgresConnection(AbstractDatabaseConnection):
    def __init__(self, config):
        self.config = config
        self.pool = None

    async def connect(self):
        logger.info("Connecting to PostgreSQL...")
        self.pool = await asyncpg.create_pool(
            host=self.config.postgres_host,
            port=self.config.postgres_port,
            database=self.config.postgres_db,
            user=self.config.postgres_user,
            password=self.config.postgres_password,
            min_size=10,
            max_size=20
        )
        logger.info("Connected to PostgreSQL")

    async def close(self):
        if self.pool:
            await self.pool.close()
            logger.info("Closed PostgreSQL connection")