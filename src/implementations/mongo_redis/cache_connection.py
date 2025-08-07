import logging

import redis.asyncio as redis

from src.ugc_benchmark_core.cache import AbstractCacheConnection

logger = logging.getLogger(__name__)


class RedisCacheConnection(AbstractCacheConnection):
    def __init__(self, host: str, port: int, db: int):
        self.host = host
        self.port = port
        self.db = db
        self.client: redis.Redis | None = None

    async def connect(self):
        logger.info(
            f"Подключение к Redis по адресу {self.host}:{self.port}, DB {self.db}"
        )
        self.client = redis.Redis(
            host=self.host, port=self.port, db=self.db, decode_responses=True
        )
        await self.client.ping()
        logger.info("Подключение к Redis установлено.")

    async def close(self):
        if self.client:
            await self.client.close()
            logger.info("Соединение с Redis закрыто.")
