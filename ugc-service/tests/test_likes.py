import uuid

import pytest
from dateutil.parser import isoparse

BASE = "/api/v1"


@pytest.mark.asyncio
class TestLikesAPI:
    """Тесты для API лайков"""

    async def test_create_like(self, async_client, sample_like_data):
        """Тест создания лайка"""
        url = f"{BASE}/likes/"
        payload = sample_like_data

        resp = await async_client.post(url, json=payload)

        assert resp.status_code == 201
        data = resp.json()

        assert data["user_id"] == payload["user_id"]
        assert data["film_id"] == payload["film_id"]
        assert data["rating"] == payload["rating"]

        assert uuid.UUID(data["id"])
        isoparse(data["created_at"])

    @pytest.mark.parametrize(
        "initial_rating,new_rating",
        [
            (1, 5),
            (10, 2),
            (7, 7),
        ],
    )
    async def test_update_like(
        self, async_client, sample_like_data, initial_rating, new_rating
    ):
        """Тест обновления лайка"""
        payload = {**sample_like_data, "rating": initial_rating}
        create_resp = await async_client.post(f"{BASE}/likes/", json=payload)
        assert create_resp.status_code == 201
        like_id = create_resp.json()["id"]

        resp = await async_client.put(
            f"{BASE}/likes/{like_id}", json={"rating": new_rating}
        )

        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == like_id
        assert data["rating"] == new_rating

    async def test_get_film_likes(self, async_client, sample_film_id):
        """Тест получения всех лайков для фильма"""
        for offset in range(3):
            payload = {
                "user_id": str(uuid.uuid4()),
                "film_id": str(sample_film_id),
                "rating": 7 + offset,
            }
            r = await async_client.post(f"{BASE}/likes/", json=payload)
            assert r.status_code == 201

        resp = await async_client.get(f"{BASE}/likes/film/{sample_film_id}")

        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 3
        assert all(item["film_id"] == str(sample_film_id) for item in data)
