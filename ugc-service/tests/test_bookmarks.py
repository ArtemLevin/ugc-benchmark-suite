import uuid
from dateutil.parser import isoparse
import pytest

class TestBookmarksAPI:
    """Тесты для API закладок (Bookmarks)"""

    def test_create_bookmark(self, test_client, sample_bookmark_data):
        url = "/api/v1/bookmarks/"
        payload = sample_bookmark_data

        resp = test_client.post(url, json=payload)

        assert resp.status_code == 201
        data = resp.json()
        assert data["user_id"] == payload["user_id"]
        assert data["film_id"] == payload["film_id"]
        uuid.UUID(data["id"])
        isoparse(data["created_at"])

    def test_create_duplicate_bookmark_returns_same_id(self, test_client, sample_bookmark_data):
        url = "/api/v1/bookmarks/"
        first = test_client.post(url, json=sample_bookmark_data)
        second = test_client.post(url, json=sample_bookmark_data)

        assert first.status_code == 201
        assert second.status_code == 201
        assert first.json()["id"] == second.json()["id"]

    def test_get_bookmark_by_id(self, test_client, created_bookmark):
        bm = created_bookmark
        resp = test_client.get(f"/api/v1/bookmarks/{bm.id}")

        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == str(bm.id)
        assert data["user_id"] == str(bm.user_id)
        assert data["film_id"] == str(bm.film_id)

    def test_get_nonexistent_bookmark(self, test_client):
        fake = uuid.uuid4()
        resp = test_client.get(f"/api/v1/bookmarks/{fake}")
        assert resp.status_code == 404

    def test_delete_bookmark(self, test_client, created_bookmark):
        bm = created_bookmark
        del_resp = test_client.delete(f"/api/v1/bookmarks/{bm.id}")
        assert del_resp.status_code == 204
        assert del_resp.text == ""

        get_resp = test_client.get(f"/api/v1/bookmarks/{bm.id}")
        assert get_resp.status_code == 404

    def test_get_user_bookmarks(self, test_client, sample_user_id):
        # создаём 3 разные закладки для одного пользователя
        for _ in range(3):
            payload = {"user_id": str(sample_user_id), "film_id": str(uuid.uuid4())}
            r = test_client.post("/api/v1/bookmarks/", json=payload)
            assert r.status_code == 201

        resp = test_client.get(f"/api/v1/bookmarks/user/{sample_user_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 3
        assert all(item["user_id"] == str(sample_user_id) for item in data)

    @pytest.mark.parametrize(
        "user_id,film_id,exists",
        [
            # Зафиксируем «существующую» закладку
            pytest.lazy_fixture("created_bookmark") + (True,),
            (str(uuid.uuid4()), str(uuid.uuid4()), False),
        ],
    )
    def test_check_bookmark_exists_and_not(self, test_client, user_id, film_id, exists):
        if hasattr(user_id, "user_id"):
            uid, fid = str(user_id.user_id), str(user_id.film_id)
        else:
            uid, fid = user_id, film_id

        resp = test_client.get(f"/api/v1/bookmarks/check/{uid}/{fid}")
        assert resp.status_code == 200
        assert resp.json() is exists