from uuid import uuid4

import pytest


class TestBookmarksAPI:
    """Тесты для API закладок"""

    @pytest.mark.asyncio
    async def test_create_bookmark(self, test_client, sample_bookmark_data):
        """Тест создания закладки"""
        response = test_client.post("/api/v1/bookmarks/", json=sample_bookmark_data)
        assert response.status_code == 201
        data = response.json()
        assert data["user_id"] == sample_bookmark_data["user_id"]
        assert data["film_id"] == sample_bookmark_data["film_id"]
        assert "id" in data
        assert "created_at" in data

    @pytest.mark.asyncio
    async def test_create_duplicate_bookmark(self, test_client, sample_bookmark_data):
        """Тест создания дубликата закладки"""
        # Создаем первую закладку
        response1 = test_client.post("/api/v1/bookmarks/", json=sample_bookmark_data)
        assert response1.status_code == 201

        # Пытаемся создать такую же
        response2 = test_client.post("/api/v1/bookmarks/", json=sample_bookmark_data)
        assert response2.status_code == 201

        # Должны получить ту же самую закладку
        assert response1.json()["id"] == response2.json()["id"]

    @pytest.mark.asyncio
    async def test_get_bookmark(self, test_client, created_bookmark):
        """Тест получения закладки по ID"""
        response = test_client.get(f"/api/v1/bookmarks/{created_bookmark.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(created_bookmark.id)
        assert data["user_id"] == str(created_bookmark.user_id)
        assert data["film_id"] == str(created_bookmark.film_id)

    @pytest.mark.asyncio
    async def test_get_nonexistent_bookmark(self, test_client):
        """Тест получения несуществующей закладки"""
        fake_id = uuid4()
        response = test_client.get(f"/api/v1/bookmarks/{fake_id}")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_bookmark(self, test_client, created_bookmark):
        """Тест удаления закладки"""
        response = test_client.delete(f"/api/v1/bookmarks/{created_bookmark.id}")
        assert response.status_code == 204

        # Проверяем, что закладка удалена
        get_response = test_client.get(f"/api/v1/bookmarks/{created_bookmark.id}")
        assert get_response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_user_bookmarks(
        self, test_client, sample_user_id, sample_film_id
    ):
        """Тест получения закладок пользователя"""
        # Создаем несколько закладок
        for _i in range(3):
            bookmark_data = {
                "user_id": str(sample_user_id),
                "film_id": str(uuid4()),  # Разные фильмы
            }
            response = test_client.post("/api/v1/bookmarks/", json=bookmark_data)
            assert response.status_code == 201

        # Получаем закладки пользователя
        response = test_client.get(f"/api/v1/bookmarks/user/{sample_user_id}")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
        assert all(item["user_id"] == str(sample_user_id) for item in data)

    @pytest.mark.asyncio
    async def test_check_bookmark_exists(self, test_client, created_bookmark):
        """Тест проверки существования закладки"""
        response = test_client.get(
            f"/api/v1/bookmarks/check/{created_bookmark.user_id}/{created_bookmark.film_id}"
        )
        assert response.status_code == 200
        assert response.json() is True

    @pytest.mark.asyncio
    async def test_check_bookmark_not_exists(
        self, test_client, sample_user_id, sample_film_id
    ):
        """Тест проверки несуществующей закладки"""
        response = test_client.get(
            f"/api/v1/bookmarks/check/{sample_user_id}/{sample_film_id}"
        )
        assert response.status_code == 200
        assert response.json() is False
