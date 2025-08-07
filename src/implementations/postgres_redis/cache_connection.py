
import redis.asyncio as redis
import logging

from src.ugc_benchmark_core.cache import AbstractCacheConnection

logger = logging.getLogger(__name__)


class RedisConnection(AbstractCacheConnection):
    def __init__(self, config):
        self.config = config
        self.client = None

    async def connect(self):
        logger.info("Connecting to Redis...")
        self.client = redis.Redis(
            host=self.config.redis_host,
            port=self.config.redis_port,
            db=self.config.redis_db,
            decode_responses=False
        )
        await self.client.ping()
        logger.info("Connected to Redis")

    async def close(self):
        if self.client:
            await self.client.close()
            logger.info("Closed Redis connection")