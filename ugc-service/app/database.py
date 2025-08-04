from contextlib import asynccontextmanager
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie

from app.models.bookmark import Bookmark
from app.models.like import Like
from app.models.review import Review


class DatabaseManager:
    def __init__(self, mongodb_url: str, database_name: str):
        self.mongodb_url = mongodb_url
        self.database_name = database_name
        self.client: AsyncIOMotorClient | None = None
        self.database = None

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.disconnect()

    async def connect(self):
        try:
            self.client = AsyncIOMotorClient(self.mongodb_url)
            await self.client.admin.command('ping')
            self.database = self.client[self.database_name]

            await init_beanie(
                database=self.database,
                document_models=[Bookmark, Like, Review]
            )
            print("Database connected successfully")
        except Exception as e:
            print(f"Database connection failed: {e}")
            raise

    async def disconnect(self):
        if self.client:
            self.client.close()
            print("Database connection closed")

    @asynccontextmanager
    async def get_session(self):
        if not self.client:
            await self.connect()
        try:
            yield self.database
        except Exception as e:
            raise e

    def get_database(self):
        return self.database