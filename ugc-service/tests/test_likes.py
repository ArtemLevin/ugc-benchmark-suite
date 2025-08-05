import uuid
import pytest
from dateutil.parser import isoparse

BASE = "/api/v1"


class TestLikesAPI:
    """Тесты для API лайков"""

    def test_create_like(self, test_client, sample_like_data):
        url = f"{BASE}/likes/"
        payload = sample_like_data

        resp = test_client.post(url, json=payload)

        assert resp.status_code == 201
        data = resp.json()

        assert data["user_id"] == payload["user_id"]
        assert data["film_id"] == payload["film_id"]
        assert data["rating"] == payload["rating"]

        assert uuid.UUID(data["id"])
        isoparse(data["created_at"])

    @pytest.mark.parametrize("initial_rating,new_rating", [
        (1, 5),
        (10, 2),
        (7, 7),
    ])
    def test_update_like(self, test_client, sample_like_data, clean_database,
                         initial_rating, new_rating):
        payload = {**sample_like_data, "rating": initial_rating}
        create_resp = test_client.post(f"{BASE}/likes/", json=payload)
        assert create_resp.status_code == 201
        like_id = create_resp.json()["id"]

        resp = test_client.put(f"{BASE}/likes/{like_id}", json={"rating": new_rating})

        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == like_id
        assert data["rating"] == new_rating

    def test_get_film_likes(self, test_client, sample_film_id, clean_database):
        for offset in range(3):
            payload = {
                "user_id": str(uuid.uuid4()),
                "film_id": str(sample_film_id),
                "rating": 7 + offset,
            }
            r = test_client.post(f"{BASE}/likes/", json=payload)
            assert r.status_code == 201

        resp = test_client.get(f"{BASE}/likes/film/{sample_film_id}")

        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 3
        assert all(item["film_id"] == str(sample_film_id) for item in data)

    def test_get_average_rating(self, test_client, sample_film_id, clean_database):
        ratings = [6, 8, 10]
        for r in ratings:
            payload = {
                "user_id": str(uuid.uuid4()),
                "film_id": str(sample_film_id),
                "rating": r,
            }
            post = test_client.post(f"{BASE}/likes/", json=payload)
            assert post.status_code == 201

        expected_avg = sum(ratings) / len(ratings)

        resp = test_client.get(f"{BASE}/likes/rating/{sample_film_id}")

        assert resp.status_code == 200
        avg_rating = resp.json()
        assert isinstance(avg_rating, float)
        assert avg_rating == pytest.approx(expected_avg, rel=1e-3)