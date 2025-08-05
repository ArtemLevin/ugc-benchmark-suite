import os
import asyncio
from uuid import uuid4
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from beanie import init_beanie

from app.database import DatabaseManager
from app.models import Bookmark, Like, Review

@pytest.fixture(autouse=True, scope="session")
def set_test_env(monkeypatch):
    monkeypatch.setenv("MONGODB_URL", "mongodb://localhost:27017")
    monkeypatch.setenv("REDIS_URL",    "redis://localhost:6379/1")

@pytest.fixture(scope="session")
def test_db_name():
    return f"test_ugc_service_{uuid4().hex}"

@pytest.fixture(scope="session")
async def test_db_manager(test_db_name):
    manager = DatabaseManager(
        mongodb_url=os.getenv("MONGODB_URL"),
        database_name=test_db_name
    )
    await manager.connect()
    await init_beanie(
        database=manager.get_database(),
        document_models=[Bookmark, Like, Review]
    )
    yield manager
    await manager.get_database().client.drop_database(test_db_name)
    await manager.disconnect()

@pytest.fixture(autouse=True)
async def clean_db(test_db_manager):
    await test_db_manager.get_database().client.drop_database(test_db_manager.database_name)
    await init_beanie(
        database=test_db_manager.get_database(),
        document_models=[Bookmark, Like, Review]
    )
    yield

@pytest.fixture(scope="session")
def test_app() -> FastAPI:
    from main import app
    return app

@pytest.fixture(scope="session")
def test_client(test_app: FastAPI):
    with TestClient(test_app) as client:
        yield client

@pytest.fixture
def sample_data():
    return {
        "user_id": uuid4(),
        "film_id": uuid4(),
    }

@pytest.fixture
def sample_bookmark_data(sample_data):
    return {**sample_data}

@pytest.fixture
def sample_like_data(sample_data):
    return {**sample_data, "rating": 8}

@pytest.fixture
def sample_review_data(sample_data):
    return {
        **sample_data,
        "title":   "Отличный фильм!",
        "content": "Очень понравилось, рекомендую к просмотру.",
        "rating":  9,
    }

@pytest.fixture
async def created_bookmark(sample_bookmark_data):
    bm = Bookmark(**sample_bookmark_data)
    await bm.insert()
    return bm

@pytest.fixture
async def created_like(sample_like_data):
    like = Like(**sample_like_data)
    await like.insert()
    return like

@pytest.fixture
async def created_review(sample_review_data):
    rev = Review(**sample_review_data)
    await rev.insert()
    return rev