import pytest
from uuid import uuid4


class TestIntegration:
    """Интеграционные тесты"""

    @pytest.mark.asyncio
    async def test_user_journey(self, test_client, sample_user_id):
        """Тест полного пользовательского сценария"""
        film_id = uuid4()

        # 1. Пользователь добавляет фильм в закладки
        bookmark_data = {
            "user_id": str(sample_user_id),
            "film_id": str(film_id)
        }
        bookmark_response = test_client.post("/api/v1/bookmarks/", json=bookmark_data)
        assert bookmark_response.status_code == 201
        bookmark_id = bookmark_response.json()["id"]

        # 2. Пользователь ставит оценку фильму
        like_data = {
            "user_id": str(sample_user_id),
            "film_id": str(film_id),
            "rating": 9
        }
        like_response = test_client.post("/api/v1/likes/", json=like_data)
        assert like_response.status_code == 201
        like_id = like_response.json()["id"]

        # 3. Пользователь пишет рецензию
        review_data = {
            "user_id": str(sample_user_id),
            "film_id": str(film_id),
            "title": "Великолепный фильм!",
            "content": "Один из лучших фильмов года. Отличная игра актеров и сюжет.",
            "rating": 9
        }
        review_response = test_client.post("/api/v1/reviews/", json=review_data)
        assert review_response.status_code == 201
        review_id = review_response.json()["id"]

        # 4. Пользователь проверяет свои действия
        # Проверяем закладку
        user_bookmarks = test_client.get(f"/api/v1/bookmarks/user/{sample_user_id}")
        assert user_bookmarks.status_code == 200
        assert len(user_bookmarks.json()) == 1

        # Проверяем лайки фильма
        film_likes = test_client.get(f"/api/v1/likes/film/{film_id}")
        assert film_likes.status_code == 200
        assert len(film_likes.json()) == 1

        # Проверяем средний рейтинг
        avg_rating = test_client.get(f"/api/v1/likes/rating/{film_id}")
        assert avg_rating.status_code == 200
        assert avg_rating.json() == 9.0

        # Проверяем рецензии фильма
        film_reviews = test_client.get(f"/api/v1/reviews/film/{film_id}")
        assert film_reviews.status_code == 200
        assert len(film_reviews.json()) == 1

        # 5. Пользователь удаляет закладку
        delete_response = test_client.delete(f"/api/v1/bookmarks/{bookmark_id}")
        assert delete_response.status_code == 204

        # Проверяем, что закладка удалена
        get_bookmark_response = test_client.get(f"/api/v1/bookmarks/{bookmark_id}")
        assert get_bookmark_response.status_code == 404

        # 6. Пользователь изменяет оценку
        update_like_data = {"rating": 8}
        update_like_response = test_client.put(f"/api/v1/likes/{like_id}", json=update_like_data)
        assert update_like_response.status_code == 200
        assert update_like_response.json()["rating"] == 8

        # Проверяем обновленный средний рейтинг
        updated_avg_rating = test_client.get(f"/api/v1/likes/rating/{film_id}")
        assert updated_avg_rating.status_code == 200
        assert updated_avg_rating.json() == 8.0

    @pytest.mark.asyncio
    async def test_multiple_users_same_film(self, test_client):
        """Тест взаимодействия нескольких пользователей с одним фильмом"""
        film_id = uuid4()

        # Создаем 5 пользователей с разными действиями
        users_data = []
        for i in range(5):
            user_id = uuid4()
            user_data = {
                "user_id": user_id,
                "actions": {
                    "bookmark": i % 2 == 0,  # Каждый второй пользователь добавляет в закладки
                    "rating": 6 + i,  # Разные рейтинги
                    "review": i < 3  # Первые 3 пользователя пишут рецензии
                }
            }
            users_data.append(user_data)

        # Выполняем действия для каждого пользователя
        for user_data in users_data:
            user_id = user_data["user_id"]

            # Добавляем в закладки если нужно
            if user_data["actions"]["bookmark"]:
                bookmark_data = {
                    "user_id": str(user_id),
                    "film_id": str(film_id)
                }
                response = test_client.post("/api/v1/bookmarks/", json=bookmark_data)
                assert response.status_code == 201

            # Ставим оценку
            like_data = {
                "user_id": str(user_id),
                "film_id": str(film_id),
                "rating": user_data["actions"]["rating"]
            }
            response = test_client.post("/api/v1/likes/", json=like_data)
            assert response.status_code == 201

            # Пишем рецензию если нужно
            if user_data["actions"]["review"]:
                review_data = {
                    "user_id": str(user_id),
                    "film_id": str(film_id),
                    "title": f"Рецензия от пользователя {str(user_id)[:8]}",
                    "content": f"Мое мнение о фильме. Рейтинг: {user_data['actions']['rating']}",
                    "rating": user_data["actions"]["rating"]
                }
                response = test_client.post("/api/v1/reviews/", json=review_data)
                assert response.status_code == 201

        # Проверяем результаты
        # Общее количество лайков
        film_likes = test_client.get(f"/api/v1/likes/film/{film_id}")
        assert film_likes.status_code == 200
        assert len(film_likes.json()) == 5

        # Средний рейтинг
        avg_rating = test_client.get(f"/api/v1/likes/rating/{film_id}")
        assert avg_rating.status_code == 200
        expected_avg = sum(user["actions"]["rating"] for user in users_data) / 5
        assert abs(avg_rating.json() - expected_avg) < 0.01

        # Количество закладок
        bookmark_count = sum(1 for user in users_data if user["actions"]["bookmark"])
        # Получаем все закладки для фильма (через фильтрацию)
        all_bookmarks = test_client.get("/api/v1/bookmarks/user/" + str(users_data[0]["user_id"]))

        # Количество рецензий
        review_count = sum(1 for user in users_data if user["actions"]["review"])
        film_reviews = test_client.get(f"/api/v1/reviews/film/{film_id}")
        assert film_reviews.status_code == 200
        assert len(film_reviews.json()) == review_count