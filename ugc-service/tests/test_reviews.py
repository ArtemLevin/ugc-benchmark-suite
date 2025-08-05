import uuid
import pytest
from dateutil.parser import isoparse

BASE = "/api/v1"


class TestReviewsAPI:
    """Тесты для API рецензий"""

    def test_create_review(self, test_client, sample_review_data, clean_database):
        url = f"{BASE}/reviews/"
        payload = sample_review_data

        response = test_client.post(url, json=payload)

        assert response.status_code == 201
        data = response.json()

        assert data["user_id"] == payload["user_id"]
        assert data["film_id"] == payload["film_id"]
        assert data["title"] == payload["title"]
        assert data["content"] == payload["content"]
        assert data["rating"] == payload["rating"]

        assert uuid.UUID(data["id"])
        isoparse(data["created_at"])


    @pytest.mark.parametrize("new_title,new_content", [
        ("Новый заголовок", "Новое содержание"),
        ("Ещё один заголовок", "Ещё один текст рецензии"),
    ])
    def test_update_review(self, test_client, created_review, new_title, new_content):
        review_id = str(created_review.id)
        url = f"{BASE}/reviews/{review_id}"
        payload = {"title": new_title, "content": new_content}

        response = test_client.put(url, json=payload)

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == review_id
        assert data["title"] == new_title
        assert data["content"] == new_content


    def test_get_film_reviews(self, test_client, sample_film_id, clean_database):
        for i in range(2):
            payload = {
                "user_id": str(uuid.uuid4()),
                "film_id": str(sample_film_id),
                "title": f"Рецензия {i+1}",
                "content": f"Содержание {i+1}",
                "rating": 8,
            }
            resp = test_client.post(f"{BASE}/reviews/", json=payload)
            assert resp.status_code == 201

        response = test_client.get(f"{BASE}/reviews/film/{sample_film_id}")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list) and len(data) == 2
        assert all(item["film_id"] == str(sample_film_id) for item in data)


    def test_get_user_reviews(self, test_client, sample_user_id, clean_database):
        for i in range(2):
            payload = {
                "user_id": str(sample_user_id),
                "film_id": str(uuid.uuid4()),
                "title": f"Моя рецензия {i+1}",
                "content": f"Моё мнение {i+1}",
                "rating": 7 + i,
            }
            resp = test_client.post(f"{BASE}/reviews/", json=payload)
            assert resp.status_code == 201

        response = test_client.get(f"{BASE}/reviews/user/{sample_user_id}")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list) and len(data) == 2
        assert all(item["user_id"] == str(sample_user_id) for item in data)