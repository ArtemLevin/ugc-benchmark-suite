import pytest
import asyncio
from typing import AsyncGenerator, Generator
from fastapi import FastAPI
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from uuid import UUID, uuid4
import os

from app.config import settings
from app.database import DatabaseManager
from app.models.bookmark import Bookmark
from app.models.like import Like
from app.models.review import Review

os.environ['MONGODB_URL'] = 'mongodb://localhost:27017/test_ugc_service'
os.environ['REDIS_URL'] = 'redis://localhost:6379/1'


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_app() -> AsyncGenerator[FastAPI, None]:
    from main import app
    yield app


@pytest.fixture(scope="function")
async def test_client(test_app: FastAPI) -> AsyncGenerator[TestClient, None]:
    """Создает тестовый клиент для API"""
    with TestClient(test_app) as client:
        yield client


@pytest.fixture(scope="session")
async def test_db_manager() -> AsyncGenerator[DatabaseManager, None]:
    """Создает менеджер тестовой базы данных"""
    db_manager = DatabaseManager(
        mongodb_url='mongodb://localhost:27017/test_ugc_service',
        database_name='test_ugc_service'
    )
    await db_manager.connect()

    # Инициализация Beanie с тестовыми моделями
    await init_beanie(
        database=db_manager.get_database(),
        document_models=[Bookmark, Like, Review]
    )

    yield db_manager

    # Cleanup
    await db_manager.get_database().client.drop_database('test_ugc_service')
    await db_manager.disconnect()


@pytest.fixture(scope="function")
async def clean_database(test_db_manager):
    """Очищает базу данных перед каждым тестом"""
    # Удаление всех документов
    await Bookmark.delete_all()
    await Like.delete_all()
    await Review.delete_all()
    yield test_db_manager


@pytest.fixture
def sample_user_id() -> UUID:
    """Генерирует ID тестового пользователя"""
    return uuid4()


@pytest.fixture
def sample_film_id() -> UUID:
    """Генерирует ID тестового фильма"""
    return uuid4()


@pytest.fixture
def sample_bookmark_data(sample_user_id, sample_film_id):
    """Создает тестовые данные для закладки"""
    return {
        "user_id": str(sample_user_id),
        "film_id": str(sample_film_id)
    }


@pytest.fixture
def sample_like_data(sample_user_id, sample_film_id):
    """Создает тестовые данные для лайка"""
    return {
        "user_id": str(sample_user_id),
        "film_id": str(sample_film_id),
        "rating": 8
    }


@pytest.fixture
def sample_review_data(sample_user_id, sample_film_id):
    """Создает тестовые данные для рецензии"""
    return {
        "user_id": str(sample_user_id),
        "film_id": str(sample_film_id),
        "title": "Отличный фильм!",
        "content": "Очень понравилось, рекомендую к просмотру.",
        "rating": 9
    }


@pytest.fixture
async def created_bookmark(clean_database, sample_bookmark_data):
    """Создает тестовую закладку в базе данных"""
    bookmark = Bookmark(
        user_id=UUID(sample_bookmark_data["user_id"]),
        film_id=UUID(sample_bookmark_data["film_id"])
    )
    await bookmark.insert()
    return bookmark


@pytest.fixture
async def created_like(clean_database, sample_like_data):
    """Создает тестовый лайк в базе данных"""
    like = Like(
        user_id=UUID(sample_like_data["user_id"]),
        film_id=UUID(sample_like_data["film_id"]),
        rating=sample_like_data["rating"]
    )
    await like.insert()
    return like


@pytest.fixture
async def created_review(clean_database, sample_review_data):
    """Создает тестовую рецензию в базе данных"""
    review = Review(
        user_id=UUID(sample_review_data["user_id"]),
        film_id=UUID(sample_review_data["film_id"]),
        title=sample_review_data["title"],
        content=sample_review_data["content"],
        rating=sample_review_data["rating"]
    )
    await review.insert()
    return review