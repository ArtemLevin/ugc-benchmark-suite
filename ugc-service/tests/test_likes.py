from uuid import uuid4

import pytest


class TestLikesAPI:
    """Тесты для API лайков"""

    @pytest.mark.asyncio
    async def test_create_like(self, test_client, sample_like_data):
        """Тест создания лайка"""
        response = test_client.post("/api/v1/likes/", json=sample_like_data)
        assert response.status_code == 201
        data = response.json()
        assert data["user_id"] == sample_like_data["user_id"]
        assert data["film_id"] == sample_like_data["film_id"]
        assert data["rating"] == sample_like_data["rating"]
        assert "id" in data
        assert "created_at" in data

    @pytest.mark.asyncio
    async def test_update_like(self, test_client, created_like):
        """Тест обновления лайка"""
        update_data = {"rating": 5}
        response = test_client.put(f"/api/v1/likes/{created_like.id}", json=update_data)
        assert response.status_code == 200
        data = response.json()
        assert data["rating"] == 5
        assert data["id"] == str(created_like.id)

    @pytest.mark.asyncio
    async def test_get_film_likes(self, test_client, sample_film_id, sample_user_id):
        """Тест получения лайков фильма"""
        # Создаем несколько лайков для одного фильма
        for i in range(3):
            like_data = {
                "user_id": str(uuid4()),  # Разные пользователи
                "film_id": str(sample_film_id),
                "rating": 7 + i,
            }
            response = test_client.post("/api/v1/likes/", json=like_data)
            assert response.status_code == 201

        # Получаем лайки фильма
        response = test_client.get(f"/api/v1/likes/film/{sample_film_id}")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
        assert all(item["film_id"] == str(sample_film_id) for item in data)

    @pytest.mark.asyncio
    async def test_get_average_rating(self, test_client, sample_film_id):
        """Тест получения среднего рейтинга"""
        # Создаем лайки с разными рейтингами
        ratings = [6, 8, 10]
        for rating in ratings:
            like_data = {
                "user_id": str(uuid4()),
                "film_id": str(sample_film_id),
                "rating": rating,
            }
            response = test_client.post("/api/v1/likes/", json=like_data)
            assert response.status_code == 201

        # Получаем средний рейтинг
        response = test_client.get(f"/api/v1/likes/rating/{sample_film_id}")
        assert response.status_code == 200
        avg_rating = response.json()
        expected_avg = sum(ratings) / len(ratings)
        assert abs(avg_rating - expected_avg) < 0.01
