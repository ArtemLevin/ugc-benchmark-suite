import uuid
import pytest
from dateutil.parser import isoparse

BASE = "/api/v1"


class TestUserJourney:
    """Пошаговый сценарий действий одного пользователя"""

    def test_bookmark_lifecycle(self, test_client, sample_user_id, clean_database):
        film_id = uuid.uuid4()
        url_create = f"{BASE}/bookmarks/"
        payload = {"user_id": str(sample_user_id), "film_id": str(film_id)}

        resp_create = test_client.post(url_create, json=payload)
        assert resp_create.status_code == 201
        data = resp_create.json()
        uuid.UUID(data["id"])
        isoparse(data["created_at"])

        bookmark_id = data["id"]

        resp_get = test_client.get(f"{BASE}/bookmarks/{bookmark_id}")
        assert resp_get.status_code == 200
        got = resp_get.json()
        assert got["user_id"] == payload["user_id"]
        assert got["film_id"] == payload["film_id"]

        resp_del = test_client.delete(f"{BASE}/bookmarks/{bookmark_id}")
        assert resp_del.status_code == 204
        assert resp_del.text == ""

        resp_get2 = test_client.get(f"{BASE}/bookmarks/{bookmark_id}")
        assert resp_get2.status_code == 404

    def test_like_and_average_rating(self, test_client, sample_user_id, clean_database):
        film_id = uuid.uuid4()
        like_url = f"{BASE}/likes/"
        avg_url = f"{BASE}/likes/rating/{film_id}"

        payload = {
            "user_id": str(sample_user_id),
            "film_id": str(film_id),
            "rating": 7,
        }

        resp_like = test_client.post(like_url, json=payload)
        assert resp_like.status_code == 201
        like_data = resp_like.json()
        assert uuid.UUID(like_data["id"])

        resp_avg = test_client.get(avg_url)
        assert resp_avg.status_code == 200
        assert resp_avg.json() == pytest.approx(7.0)

    def test_review_and_list_reviews(self, test_client, sample_user_id, clean_database):
        film_id = uuid.uuid4()
        review_url = f"{BASE}/reviews/"
        list_url = f"{BASE}/reviews/film/{film_id}"

        payload = {
            "user_id": str(sample_user_id),
            "film_id": str(film_id),
            "title": "Отлично!",
            "content": "Описание...",
            "rating": 8,
        }

        resp = test_client.post(review_url, json=payload)
        assert resp.status_code == 201
        review = resp.json()
        uuid.UUID(review["id"])
        isoparse(review["created_at"])

        resp_list = test_client.get(list_url)
        assert resp_list.status_code == 200
        lst = resp_list.json()
        assert isinstance(lst, list) and len(lst) == 1
        assert lst[0]["user_id"] == payload["user_id"]

    def test_update_like(self, test_client, sample_user_id, clean_database):
        film_id = uuid.uuid4()
        payload = {"user_id": str(sample_user_id), "film_id": str(film_id), "rating": 5}
        resp1 = test_client.post(f"{BASE}/likes/", json=payload)
        assert resp1.status_code == 201
        like_id = resp1.json()["id"]

        update_payload = {"rating": 10}
        resp2 = test_client.put(f"{BASE}/likes/{like_id}", json=update_payload)
        assert resp2.status_code == 200
        assert resp2.json()["rating"] == 10

        resp_avg = test_client.get(f"{BASE}/likes/rating/{film_id}")
        assert resp_avg.status_code == 200
        assert resp_avg.json() == pytest.approx(10.0)


@pytest.mark.parametrize(
    "user_actions, expected",
    [
        # первый пользователь только лайк
        ({"bookmark": False, "rating": 6, "review": False}, True),
        # второй — всё сразу
        ({"bookmark": True, "rating": 8, "review": True}, True),
        # третий — только рецензия
        ({"bookmark": False, "rating": 7, "review": True}, False),
    ],
)
def test_multiple_users_same_film(test_client, clean_database, user_actions, expected):
    """
    Параметризованный тест: несколько пользователей делают разные действия,
    проверяем итоговую статистику.
    """
    film_id = uuid.uuid4()
    ratings = []

    # Arrange & Act
    for _ in range(5):
        uid = uuid.uuid4()
        # bookmark
        if user_actions["bookmark"]:
            r = test_client.post(
                f"{BASE}/bookmarks/", 
                json={"user_id": str(uid), "film_id": str(film_id)}
            )
            assert r.status_code == 201

        # like
        rating = user_actions["rating"]
        ratings.append(rating)
        r_like = test_client.post(
            f"{BASE}/likes/",
            json={"user_id": str(uid), "film_id": str(film_id), "rating": rating},
        )
        assert r_like.status_code == 201

        # review
        if user_actions["review"]:
            r_rev = test_client.post(
                f"{BASE}/reviews/",
                json={
                    "user_id": str(uid),
                    "film_id": str(film_id),
                    "title": "Тест",
                    "content": "Тестовый текст",
                    "rating": rating,
                },
            )
            assert r_rev.status_code == 201

    resp_likes = test_client.get(f"{BASE}/likes/film/{film_id}")
    assert resp_likes.status_code == 200
    assert len(resp_likes.json()) == 5

    expected_avg = sum(ratings) / len(ratings)
    resp_avg = test_client.get(f"{BASE}/likes/rating/{film_id}")
    assert resp_avg.status_code == 200
    assert resp_avg.json() == pytest.approx(expected_avg, rel=1e-3)

    resp_revs = test_client.get(f"{BASE}/reviews/film/{film_id}")
    assert resp_revs.status_code == 200
    expected_reviews = 5 if user_actions["review"] else 0
    assert len(resp_revs.json()) == expected_reviews