from contextlib import asynccontextmanager

import structlog
from redis.asyncio import ConnectionPool, Redis

logger = structlog.get_logger(__name__)


class RedisManager:
    def __init__(self, redis_url: str):
        self.redis_url = redis_url
        self.pool = None
        self.client = None

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.disconnect()

    async def connect(self):
        try:
            self.pool = ConnectionPool.from_url(self.redis_url)
            self.client = Redis(connection_pool=self.pool)
            await self.client.ping()
            logger.info("Redis connected successfully")
        except Exception as e:
            logger.error("Redis connection failed", error=str(e))
            raise

    async def disconnect(self):
        if self.client:
            await self.client.close()
            logger.info("Redis connection closed")

    @asynccontextmanager
    async def get_client(self):
        if not self.client:
            await self.connect()
        try:
            yield self.client
        except Exception as e:
            raise e

    def get_redis_client(self):
        return self.client
