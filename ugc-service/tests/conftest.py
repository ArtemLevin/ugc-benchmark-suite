import os
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from app.database import DatabaseManager
from app.main import app as application
from app.models.bookmark import Bookmark
from app.models.like import Like
from app.models.review import Review
from beanie import init_beanie
from fastapi import FastAPI
from httpx import AsyncClient

os.environ["MONGODB_URL"] = os.getenv(
    "MONGODB_URL", "mongodb://localhost:27017/test_ugc_service"
)
os.environ["REDIS_URL"] = os.getenv("REDIS_URL", "redis://localhost:6379/1")


@pytest.fixture(scope="session")
def test_db_name():
    """
    Генерируем уникальное имя БД для сессии тестов
    чтобы избежать коллизий при параллельном запуске.
    """
    return f"test_ugc_service_{uuid4().hex}"


@pytest_asyncio.fixture(scope="function")
async def test_db_manager(test_db_name):
    """
    Поднимаем реальное соединение к Mongo, инициализируем Beanie
    с нужными моделями. После всех тестов — дропаем БД.
    """
    # Получаем базовый URL без указания конкретной БД
    base_mongodb_url = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    # Убеждаемся, что в базовом URL нет пути к БД
    if "/" in base_mongodb_url.replace("mongodb://", "").replace("mongodb+srv://", ""):
        # Если в URL уже есть путь (например, mongodb://host:port/some_db),
        # разбираем его, чтобы получить только хост:порт
        from urllib.parse import urlparse

        parsed = urlparse(base_mongodb_url)
        # Собираем URL обратно без пути
        base_mongodb_url = f"{parsed.scheme}://{parsed.netloc}"

    # Формируем полный URL с именем тестовой БД
    # Правильный способ: указываем имя БД как параметр для AsyncIOMotorClient или Beanie
    # но передаем базовый URL для подключения

    manager = DatabaseManager(
        mongodb_url=base_mongodb_url,  # Передаем URL без указания конкретной БД в пути
        database_name=test_db_name,  # Имя тестовой БД передаем отдельно
    )
    await manager.connect()
    await init_beanie(
        database=manager.get_database(),
        document_models=[Bookmark, Like, Review],
    )
    yield manager
    await manager.get_database().client.drop_database(test_db_name)
    await manager.disconnect()


@pytest_asyncio.fixture(autouse=True)
async def clean_db(test_db_manager):
    await Bookmark.delete_all()
    await Like.delete_all()
    await Review.delete_all()
    yield


@pytest.fixture(scope="session")
def test_app() -> FastAPI:
    """
    Возвращаем наш FastAPI-app для клиента.
    """
    return application


# Импорт ASGITransport для совместимости
try:
    from httpx import ASGITransport
except ImportError:
    try:
        from httpx._transports.asgi import ASGITransport
    except ImportError:
        # Если не можем импортировать, используем напрямую с httpx
        ASGITransport = None


@pytest_asyncio.fixture
async def async_client(test_app) -> AsyncClient:
    """Создает асинхронный тестовый клиент для API."""
    if ASGITransport:
        transport = ASGITransport(app=test_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client
    else:
        async with AsyncClient(app=test_app, base_url="http://test") as client:
            yield client


@pytest.fixture
def sample_user_id():
    """Генерирует ID тестового пользователя."""
    return uuid4()


@pytest.fixture
def sample_film_id():
    """Генерирует ID тестового фильма."""
    return uuid4()


@pytest.fixture
def sample_bookmark_data(sample_user_id, sample_film_id):
    """Создает тестовые данные для закладки."""
    return {
        "user_id": str(sample_user_id),
        "film_id": str(sample_film_id),
    }


@pytest.fixture
def sample_like_data(sample_user_id, sample_film_id):
    """Создает тестовые данные для лайка."""
    return {
        "user_id": str(sample_user_id),
        "film_id": str(sample_film_id),
        "rating": 8,
    }


@pytest.fixture
def sample_review_data(sample_user_id, sample_film_id):
    """Создает тестовые данные для рецензии."""
    return {
        "user_id": str(sample_user_id),
        "film_id": str(sample_film_id),
        "title": "Отличный фильм!",
        "content": "Очень понравилось, рекомендую к просмотру.",
        "rating": 9,
    }


@pytest_asyncio.fixture
async def created_bookmark(sample_bookmark_data):
    """Создает тестовую закладку в базе данных."""
    bm = Bookmark(
        user_id=UUID(sample_bookmark_data["user_id"]),
        film_id=UUID(sample_bookmark_data["film_id"]),
    )
    await bm.insert()
    return bm


@pytest_asyncio.fixture
async def created_like(sample_like_data):
    """Создает тестовый лайк в базе данных."""
    like = Like(
        user_id=UUID(sample_like_data["user_id"]),
        film_id=UUID(sample_like_data["film_id"]),
        rating=sample_like_data["rating"],
    )
    await like.insert()
    return like


@pytest_asyncio.fixture
async def created_review(sample_review_data):
    """Создает тестовую рецензию в базе данных."""
    rev = Review(
        user_id=UUID(sample_review_data["user_id"]),
        film_id=UUID(sample_review_data["film_id"]),
        title=sample_review_data["title"],
        content=sample_review_data["content"],
        rating=sample_review_data["rating"],
    )
    await rev.insert()
    return rev
