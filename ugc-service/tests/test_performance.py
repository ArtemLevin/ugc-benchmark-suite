from uuid import uuid4

import pytest
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor
from typing import List


class TestPerformance:
    """Нагрузочные тесты"""

    @pytest.mark.asyncio
    async def test_concurrent_bookmark_creation(self, test_client, sample_user_id):
        """Тест одновременного создания множества закладок"""
        start_time = time.time()

        # Создаем 50 закладок параллельно
        tasks = []
        for i in range(50):
            bookmark_data = {
                "user_id": str(sample_user_id),
                "film_id": str(uuid4())
            }
            task = asyncio.create_task(
                asyncio.to_thread(
                    test_client.post,
                    "/api/v1/bookmarks/",
                    json=bookmark_data
                )
            )
            tasks.append(task)

        responses = await asyncio.gather(*tasks)

        # Проверяем результаты
        successful_creations = sum(1 for r in responses if r.status_code == 201)
        assert successful_creations == 50

        end_time = time.time()
        total_time = end_time - start_time
        print(f"Created 50 bookmarks in {total_time:.2f} seconds")

        # Проверяем, что время выполнения приемлемое (меньше 5 секунд)
        assert total_time < 5.0

    @pytest.mark.asyncio
    async def test_bulk_like_creation_and_rating_calculation(self, test_client, sample_film_id):
        """Тест массового создания лайков и расчета рейтинга"""
        start_time = time.time()

        # Создаем 30 лайков с разными рейтингами
        ratings = [6, 7, 8, 9, 10] * 6  # 30 оценок
        tasks = []

        for rating in ratings:
            like_data = {
                "user_id": str(uuid4()),
                "film_id": str(sample_film_id),
                "rating": rating
            }
            task = asyncio.create_task(
                asyncio.to_thread(
                    test_client.post,
                    "/api/v1/likes/",
                    json=like_data
                )
            )
            tasks.append(task)

        responses = await asyncio.gather(*tasks)
        successful_creations = sum(1 for r in responses if r.status_code == 201)
        assert successful_creations == 30

        # Получаем средний рейтинг
        rating_response = test_client.get(f"/api/v1/likes/rating/{sample_film_id}")
        assert rating_response.status_code == 200

        avg_rating = rating_response.json()
        expected_avg = sum(ratings) / len(ratings)
        assert abs(avg_rating - expected_avg) < 0.01

        end_time = time.time()
        total_time = end_time - start_time
        print(f"Bulk like creation and rating calculation took {total_time:.2f} seconds")
        assert total_time < 3.0

    @pytest.mark.asyncio
    async def test_concurrent_review_operations(self, test_client):
        """Тест одновременных операций с рецензиями"""
        start_time = time.time()

        # Создаем 20 рецензий параллельно
        create_tasks = []
        for i in range(20):
            review_data = {
                "user_id": str(uuid4()),
                "film_id": str(uuid4()),
                "title": f"Рецензия {i + 1}",
                "content": f"Содержание рецензии {i + 1}" * 10,  # Длинный текст
                "rating": (i % 10) + 1
            }
            task = asyncio.create_task(
                asyncio.to_thread(
                    test_client.post,
                    "/api/v1/reviews/",
                    json=review_data
                )
            )
            create_tasks.append(task)

        create_responses = await asyncio.gather(*create_tasks)
        successful_creations = sum(1 for r in create_responses if r.status_code == 201)
        assert successful_creations == 20

        end_time = time.time()
        total_time = end_time - start_time
        print(f"Created 20 reviews in {total_time:.2f} seconds")
        assert total_time < 4.0

    @pytest.mark.asyncio
    async def test_database_connection_pool_performance(self, test_client, sample_user_id):
        """Тест производительности пула соединений"""
        start_time = time.time()

        # Выполняем 100 последовательных операций
        successful_operations = 0
        for i in range(100):
            bookmark_data = {
                "user_id": str(sample_user_id),
                "film_id": str(uuid4())
            }
            response = test_client.post("/api/v1/bookmarks/", json=bookmark_data)
            if response.status_code == 201:
                successful_operations += 1

                # Удаляем закладку сразу после создания
                bookmark_id = response.json()["id"]
                delete_response = test_client.delete(f"/api/v1/bookmarks/{bookmark_id}")
                if delete_response.status_code != 204:
                    print(f"Warning: Failed to delete bookmark {bookmark_id}")

        assert successful_operations == 100

        end_time = time.time()
        total_time = end_time - start_time
        operations_per_second = 200 / total_time  # 100 созданий + 100 удалений
        print(f"Performed 200 operations in {total_time:.2f} seconds ({operations_per_second:.2f} ops/sec)")

        # Должно быть не менее 50 операций в секунду
        assert operations_per_second > 50