import logging

from motor.motor_asyncio import AsyncIOMotorClient

from src.ugc_benchmark_core.database import AbstractDatabaseConnection

logger = logging.getLogger(__name__)


class MongoDbConnection(AbstractDatabaseConnection):
    def __init__(self, uri: str, db_name: str):
        self.uri = uri
        self.db_name = db_name
        self.client: AsyncIOMotorClient | None = None
        self.db = None

    async def connect(self):
        logger.info(f"Подключение к MongoDB по адресу {self.uri}")
        self.client = AsyncIOMotorClient(self.uri)
        self.db = self.client[self.db_name]
        await self.client.admin.command("ping")
        logger.info("Подключение к MongoDB установлено.")

    async def close(self):
        if self.client:
            self.client.close()
            logger.info("Соединение с MongoDB закрыто.")
