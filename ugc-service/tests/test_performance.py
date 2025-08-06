import asyncio
import time
import uuid

import pytest

BASE = "/api/v1"


@pytest.mark.parametrize(
    "count, timeout_sec",
    [
        (50, 5.0),  # 50 параллельных закладок за ≤5 сек
        (100, 10.0),  # 100 — за ≤10 сек (пример расширения)
    ],
)
@pytest.mark.asyncio
async def test_concurrent_bookmark_creation(
    async_client, sample_user_id, count, timeout_sec
):
    """
    Параметризованный нагрузочный тест: создаём `count` закладок параллельно
    и проверяем, что прошло не дольше `timeout_sec`.
    """
    start = time.perf_counter()
    tasks = []
    for _ in range(count):
        payload = {"user_id": str(sample_user_id), "film_id": str(uuid.uuid4())}
        tasks.append(async_client.post(BASE + "/bookmarks/", json=payload))

    responses = await asyncio.gather(*tasks)

    assert sum(1 for r in responses if r.status_code == 201) == count

    elapsed = time.perf_counter() - start
    print(f"Created {count} bookmarks in {elapsed:.2f}s (timeout {timeout_sec}s)")
    assert elapsed < timeout_sec


@pytest.mark.asyncio
async def test_concurrent_review_creation(async_client):
    """
    Создаём 20 рецензий параллельно и проверяем время.
    """
    count = 20
    start = time.perf_counter()
    tasks = []
    for i in range(count):
        payload = {
            "user_id": str(uuid.uuid4()),
            "film_id": str(uuid.uuid4()),
            "title": f"Review #{i + 1}",
            "content": "Long text " * 20,
            "rating": (i % 10) + 1,
        }
        tasks.append(async_client.post(BASE + "/reviews/", json=payload))

    resp_list = await asyncio.gather(*tasks)
    created = sum(1 for r in resp_list if r.status_code == 201)
    assert created == count

    elapsed = time.perf_counter() - start
    print(f"Created {count} reviews in {elapsed:.2f}s")
    assert elapsed < 4.0


@pytest.mark.asyncio
async def test_db_connection_pool_performance(async_client, sample_user_id):
    """
    Последовательные операции: 100 созданий + 100 удалений.
    Измеряем ops/sec на уровне приложения + БД.
    """
    count = 100
    start = time.perf_counter()
    ops = 0

    for _ in range(count):
        bm_payload = {"user_id": str(sample_user_id), "film_id": str(uuid.uuid4())}
        create = await async_client.post(BASE + "/bookmarks/", json=bm_payload)
        if create.status_code == 201:
            ops += 1
            bid = create.json()["id"]
            delete = await async_client.delete(BASE + f"/bookmarks/{bid}")
            if delete.status_code == 204:
                ops += 1

    elapsed = time.perf_counter() - start
    ops_per_sec = ops / elapsed
    print(f"Performed {ops} ops in {elapsed:.2f}s → {ops_per_sec:.2f} ops/sec")

    assert ops == 2 * count
    assert ops_per_sec > 50
