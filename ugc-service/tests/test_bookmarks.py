import uuid

import pytest
from dateutil.parser import isoparse


@pytest.mark.asyncio
class TestBookmarksAPI:
    """Тесты для API закладок."""

    async def test_create_bookmark(self, async_client, sample_bookmark_data):
        """Тест создания закладки."""
        resp = await async_client.post("/api/v1/bookmarks/", json=sample_bookmark_data)
        assert resp.status_code == 201
        data = resp.json()
        # Проверяем, что ID является валидным UUID
        uuid.UUID(data["id"])
        assert data["user_id"] == sample_bookmark_data["user_id"]
        assert data["film_id"] == sample_bookmark_data["film_id"]
        # Проверяем, что created_at является валидной ISO датой
        isoparse(data["created_at"])

    async def test_create_duplicate_bookmark_returns_same_id(
        self, async_client, sample_bookmark_data
    ):
        """Тест создания дубликата закладки - должен вернуть тот же ID."""
        first = await async_client.post("/api/v1/bookmarks/", json=sample_bookmark_data)
        second = await async_client.post(
            "/api/v1/bookmarks/", json=sample_bookmark_data
        )
        assert first.status_code == 201
        assert second.status_code == 201
        assert first.json()["id"] == second.json()["id"]

    async def test_get_bookmark_by_id(self, async_client, created_bookmark):
        """Тест получения закладки по ID."""
        bm = created_bookmark
        resp = await async_client.get(f"/api/v1/bookmarks/{bm.id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == str(bm.id)
        assert data["user_id"] == str(bm.user_id)
        assert data["film_id"] == str(bm.film_id)

    async def test_get_nonexistent_bookmark(self, async_client):
        """Тест получения несуществующей закладки."""
        fake_id = uuid.uuid4()
        resp = await async_client.get(f"/api/v1/bookmarks/{fake_id}")
        assert resp.status_code == 404

    async def test_delete_bookmark(self, async_client, created_bookmark):
        """Тест удаления закладки."""
        bm = created_bookmark
        del_resp = await async_client.delete(f"/api/v1/bookmarks/{bm.id}")
        assert del_resp.status_code == 204
        get_resp = await async_client.get(f"/api/v1/bookmarks/{bm.id}")
        assert get_resp.status_code == 404

    async def test_get_user_bookmarks(self, async_client, sample_user_id):
        """Тест получения всех закладок пользователя."""
        for _ in range(3):
            payload = {"user_id": str(sample_user_id), "film_id": str(uuid.uuid4())}
            r = await async_client.post("/api/v1/bookmarks/", json=payload)
            assert r.status_code == 201

        resp = await async_client.get(f"/api/v1/bookmarks/user/{sample_user_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 3
        assert all(item["user_id"] == str(sample_user_id) for item in data)

    async def test_check_bookmark_exists(self, async_client, created_bookmark):
        """Тест проверки существования закладки."""
        uid, fid = str(created_bookmark.user_id), str(created_bookmark.film_id)
        resp = await async_client.get(f"/api/v1/bookmarks/check/{uid}/{fid}")
        assert resp.status_code == 200
        assert resp.json() == True

    async def test_check_bookmark_not_exists(self, async_client):
        """Тест проверки несуществующей закладки."""
        uid, fid = str(uuid.uuid4()), str(uuid.uuid4())
        resp = await async_client.get(f"/api/v1/bookmarks/check/{uid}/{fid}")
        assert resp.status_code == 200
        assert resp.json() == False
