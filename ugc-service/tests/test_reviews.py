from uuid import uuid4

import pytest


class TestReviewsAPI:
    """Тесты для API рецензий"""

    @pytest.mark.asyncio
    async def test_create_review(self, test_client, sample_review_data):
        """Тест создания рецензии"""
        response = test_client.post("/api/v1/reviews/", json=sample_review_data)
        assert response.status_code == 201
        data = response.json()
        assert data["user_id"] == sample_review_data["user_id"]
        assert data["film_id"] == sample_review_data["film_id"]
        assert data["title"] == sample_review_data["title"]
        assert data["content"] == sample_review_data["content"]
        assert data["rating"] == sample_review_data["rating"]
        assert "id" in data
        assert "created_at" in data

    @pytest.mark.asyncio
    async def test_update_review(self, test_client, created_review):
        """Тест обновления рецензии"""
        update_data = {
            "title": "Обновленный заголовок",
            "content": "Обновленный текст рецензии",
        }
        response = test_client.put(
            f"/api/v1/reviews/{created_review.id}", json=update_data
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Обновленный заголовок"
        assert data["content"] == "Обновленный текст рецензии"
        assert data["id"] == str(created_review.id)

    @pytest.mark.asyncio
    async def test_get_film_reviews(self, test_client, sample_film_id):
        """Тест получения рецензий фильма"""
        # Создаем несколько рецензий для одного фильма
        for i in range(2):
            review_data = {
                "user_id": str(uuid4()),
                "film_id": str(sample_film_id),
                "title": f"Рецензия {i + 1}",
                "content": f"Содержание рецензии {i + 1}",
                "rating": 8,
            }
            response = test_client.post("/api/v1/reviews/", json=review_data)
            assert response.status_code == 201

        # Получаем рецензии фильма
        response = test_client.get(f"/api/v1/reviews/film/{sample_film_id}")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert all(item["film_id"] == str(sample_film_id) for item in data)

    @pytest.mark.asyncio
    async def test_get_user_reviews(self, test_client, sample_user_id):
        """Тест получения рецензий пользователя"""
        # Создаем несколько рецензий от одного пользователя
        for i in range(2):
            review_data = {
                "user_id": str(sample_user_id),
                "film_id": str(uuid4()),  # Разные фильмы
                "title": f"Моя рецензия {i + 1}",
                "content": f"Мое мнение о фильме {i + 1}",
                "rating": 7 + i,
            }
            response = test_client.post("/api/v1/reviews/", json=review_data)
            assert response.status_code == 201

        # Получаем рецензии пользователя
        response = test_client.get(f"/api/v1/reviews/user/{sample_user_id}")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert all(item["user_id"] == str(sample_user_id) for item in data)
