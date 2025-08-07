import datetime
import json
import logging
import os
import random
import uuid
from typing import Any, Dict, List

from bson import Binary

from src.implementations.mongo_redis.cache_connection import RedisCacheConnection
from src.implementations.mongo_redis.cache_repository import RedisCacheRepository
from src.implementations.mongo_redis.config import MongoRedisBenchmarkConfig
from src.implementations.mongo_redis.data_generator import MongoRedisDataGenerator
from src.implementations.mongo_redis.db_connection import MongoDbConnection
from src.implementations.mongo_redis.db_repository import MongoDbRepository
from src.ugc_benchmark_core.benchmark_runner import AbstractBenchmarkRunner
from src.ugc_benchmark_core.entities import Bookmark, Like, ReviewLike

logger = logging.getLogger(__name__)


class MongoRedisBenchmarkRunner(AbstractBenchmarkRunner):
    def __init__(self, config: MongoRedisBenchmarkConfig):
        super().__init__(config)
        self.config: MongoRedisBenchmarkConfig = config
        self.results_file_path: str | None = None
        self.test_results: Dict[str, List[Dict[str, Any]]] = {
            "static_read_tests": [],
            "realtime_tests": [],
        }
        self.summary_stats: Dict[str, Any] = {}

    async def _setup_dependencies(self):
        logger.info("Инициализация зависимостей для MongoDB + Redis...")
        self.db_connection = MongoDbConnection(
            uri=self.config.mongodb_uri, db_name=self.config.mongodb_db_name
        )
        await self.db_connection.connect()
        self.db_repo = MongoDbRepository(self.db_connection)
        self.cache_connection = RedisCacheConnection(
            host=self.config.redis_host,
            port=self.config.redis_port,
            db=self.config.redis_db,
        )
        await self.cache_connection.connect()
        self.cache_repo = RedisCacheRepository(self.cache_connection)
        self.data_generator = MongoRedisDataGenerator(self.config, self.db_repo)
        logger.info("Зависимости инициализированы.")

    async def _teardown_dependencies(self):
        logger.info("Начало закрытия зависимостей...")
        try:
            if self.db_connection:
                logger.info("Закрытие соединения с БД...")
                await self.db_connection.close()
                logger.info("Соединение с БД закрыто.")
            if self.cache_connection:
                logger.info("Закрытие соединения с кэшем...")
                await self.cache_connection.close()
                logger.info("Соединение с кэшем закрыто.")
        except Exception as e:
            logger.error(f"Ошибка при закрытии зависимостей: {e}", exc_info=True)
        finally:
            logger.info(
                "Закрытие зависимостей завершено. Переход к сохранению результатов."
            )
            logger.info(
                f"[DIAGNOSTIC] Непосредственно перед "
                f"вызовом save_results_to_file: "
                f"self.results_file_path = '{self.results_file_path}'"
            )
            try:
                await self.save_results_to_file()
                logger.info("Метод save_results_to_file вызван.")
            except Exception as e:
                logger.error(
                    f"Неожиданная ошибка ПОСЛЕ вызова save_results_to_file: {e}",
                    exc_info=True,
                )
            logger.info("=== БЕНЧМАРК ЗАВЕРШЕН (в _teardown_dependencies) ===")

    def collect_summary_stats(self):
        self.summary_stats = {
            "config": {
                "num_users": self.config.num_users,
                "num_movies": self.config.num_movies,
                "likes_per_user": self.config.likes_per_user,
            },
            "run_timestamp": datetime.datetime.now().isoformat(),
        }

    async def save_results_to_file(self):  # noqa: C901
        logger.info("--- НАЧАЛО save_results_to_file ---")
        logger.info(
            f"[DIAGNOSTIC] Значение "
            f"self.results_file_path на входе: '{self.results_file_path}'"
        )
        logger.info(
            f"[DIAGNOSTIC] Тип self.results_file_path: {type(self.results_file_path)}"
        )

        if self.results_file_path is None:
            logger.error("[DIAGNOSTIC] self.results_file_path is None!")
            logger.info("--- КОНЕЦ save_results_to_file (ранний выход) ---")
            return
        if not isinstance(self.results_file_path, str):
            logger.error(
                f"[DIAGNOSTIC] self.results_file_path "
                f"не является строкой: {self.results_file_path}"
            )
            logger.info("--- КОНЕЦ " "save_results_to_file (ранний выход) ---")
            return
        if not self.results_file_path.strip():
            logger.warning(
                "[DIAGNOSTIC] self.results_file_path - "
                "пустая строка или строка с пробелами!"
            )
            logger.info("--- КОНЕЦ save_results_to_file (ранний выход) ---")
            return

        try:
            logger.info("Сбор сводной статистики...")
            self.collect_summary_stats()
            logger.info("Сводная статистика собрана.")

            results_data = {
                "summary": self.summary_stats,
                "static_read_tests": self.test_results["static_read_tests"],
                "realtime_tests": self.test_results["realtime_tests"],
            }
            logger.info(
                f"Подготовлены данные для сохранения. "
                f"Количество тестов стат. "
                f"чтения: {len(self.test_results['static_read_tests'])}, "
                f"реал. времени: {len(self.test_results['realtime_tests'])}"
            )

            encoding = "utf-8"

            results_dir = os.path.dirname(self.results_file_path)
            logger.info(f"[DIAGNOSTIC] Проверка директории: '{results_dir}'")
            logger.info(
                f"[DIAGNOSTIC] Директория существует: {os.path.exists(results_dir)}"
            )
            if results_dir and not os.path.exists(results_dir):
                logger.info(f"[DIAGNOSTIC] Попытка создать директорию: '{results_dir}'")
                os.makedirs(results_dir, exist_ok=True)
                logger.info("[DIAGNOSTIC] Директория создана/проверена.")

            logger.info(
                f"[DIAGNOSTIC] Открытие "
                f"файла '{self.results_file_path}' с кодировкой '{encoding}'..."
            )

            if self.results_file_path.lower().endswith(".json"):
                logger.info("Сохранение в формате JSON...")
                with open(self.results_file_path, "w", encoding=encoding) as f:
                    json.dump(results_data, f, indent=4, ensure_ascii=False)
                logger.info("Сохранение в формате JSON завершено.")
            else:
                logger.info("Сохранение в формате TXT...")
                with open(self.results_file_path, "w", encoding=encoding) as f:
                    f.write(f"=== РЕЗУЛЬТАТЫ БЕНЧМАРКА ==={os.linesep}")
                    f.write(f"--- Сводная статистика ---{os.linesep}")
                    for key, value in self.summary_stats.items():
                        f.write(f"{key}: {value}{os.linesep}")
                    f.write(os.linesep)
                    f.write(f"--- Тесты статического чтения ---{os.linesep}")
                    if self.test_results["static_read_tests"]:
                        for result in self.test_results["static_read_tests"]:
                            f.write(
                                f"Тест: {result.get('test_name', 'N/A')}{os.linesep}"
                            )
                            f.write(
                                f"  Среднее время: "
                                f"{result.get('avg_time_ms', 'N/A')} ms{os.linesep}"
                            )
                            f.write(
                                f"  Минимальное время: "
                                f"{result.get('min_time_ms', 'N/A')} ms{os.linesep}"
                            )
                            f.write(
                                f"  Максимальное время:"
                                f" {result.get('max_time_ms', 'N/A')} ms{os.linesep}"
                            )
                            f.write(
                                f"  Итераций: "
                                f"{result.get('iterations', 'N/A')}{os.linesep}"
                            )
                            f.write(os.linesep)
                    else:
                        f.write(f"Нет данных{os.linesep}")
                    f.write(f"--- Тесты реального времени ---{os.linesep}")
                    if self.test_results["realtime_tests"]:
                        for result in self.test_results["realtime_tests"]:
                            f.write(
                                f"Тест: {result.get('test_name', 'N/A')}{os.linesep}"
                            )
                            f.write(
                                f"  Среднее время: "
                                f"{result.get('avg_time_ms', 'N/A')} ms{os.linesep}"
                            )
                            f.write(
                                f"  Минимальное время: "
                                f"{result.get('min_time_ms', 'N/A')} ms{os.linesep}"
                            )
                            f.write(
                                f"  Максимальное время: "
                                f"{result.get('max_time_ms', 'N/A')} ms{os.linesep}"
                            )
                            f.write(
                                f"  Итераций:"
                                f" {result.get('iterations', 'N/A')}{os.linesep}"
                            )
                            f.write(os.linesep)
                    else:
                        f.write(f"Нет данных{os.linesep}")
                logger.info("Сохранение в формате TXT завершено.")

            logger.info(
                f"Результаты бенчмарка "
                f"успешно сохранены в файл: {self.results_file_path}"
            )

            if os.path.exists(self.results_file_path):
                file_size = os.path.getsize(self.results_file_path)
                logger.info(
                    f"[DIAGNOSTIC] Файл результатов подтвержден. "
                    f"Путь: {self.results_file_path}, Размер: {file_size} байт"
                )
            else:
                logger.critical(
                    f"[DIAGNOSTIC] КРИТИЧЕСКАЯ ОШИБКА: "
                    f"Файл результатов НЕ НАЙДЕН по пути: "
                    f"{self.results_file_path} ПОСЛЕ попытки сохранения!"
                )

        except PermissionError as pe:
            logger.error(
                f"[DIAGNOSTIC] Ошибка доступа (PermissionError) "
                f"при сохранении результатов в файл {self.results_file_path}: {pe}",
                exc_info=True,
            )
        except FileNotFoundError as fnfe:
            logger.error(
                f"[DIAGNOSTIC] Ошибка пути к файлу (FileNotFoundError) "
                f"при сохранении результатов: {fnfe}. Путь: {self.results_file_path}",
                exc_info=True,
            )
        except OSError as ose:
            logger.error(
                f"[DIAGNOSTIC] Ошибка ОС (OSError) "
                f"при сохранении результатов в файл {self.results_file_path}: {ose}",
                exc_info=True,
            )
        except Exception as e:
            logger.error(
                f"[DIAGNOSTIC] Неожиданная ошибка (Exception) "
                f"при сохранении результатов в файл {self.results_file_path}: {e}",
                exc_info=True,
            )
        finally:
            logger.info("" "--- КОНЕЦ save_results_to_file ---")

    async def run_static_read_tests(self):  # noqa: C901
        logger.info("Запуск тестов статического чтения...")
        if not self.config.run_static_read_tests:
            logger.info("Тесты статического чтения отключены в конфигурации.")
            return

        if self.config.cache_warmup_enabled:
            logger.info("Тест: Получение лайков пользователя (с прогревом кэша)")
            user_id = await self.db_repo.get_random_user_id()
            if user_id:
                await self._warmup_user_likes_cache(user_id)
                times = []
                for _ in range(self.config.num_iterations_per_test):
                    start_time = datetime.datetime.now()
                    await self.cache_repo.get_user_likes(user_id)
                    end_time = datetime.datetime.now()
                    times.append((end_time - start_time).total_seconds() * 1000)
                self.test_results["static_read_tests"].append(
                    {
                        "test_name": "Получение лайков "
                        "пользователя (с прогревом кэша)",
                        "avg_time_ms": sum(times) / len(times) if times else 0,
                        "min_time_ms": min(times) if times else 0,
                        "max_time_ms": max(times) if times else 0,
                        "iterations": len(times),
                    }
                )
                await self.cache_repo.invalidate_user_likes(user_id)
            else:
                logger.warning("Не удалось получить случайный user_id для теста.")

        if self.config.cache_warmup_enabled:
            logger.info("Тест: Получение закладок пользователя (с прогревом кэша)")
            user_id = await self.db_repo.get_random_user_id()
            if user_id:
                await self._warmup_user_bookmarks_cache(user_id)
                times = []
                for _ in range(self.config.num_iterations_per_test):
                    start_time = datetime.datetime.now()
                    await self.cache_repo.get_user_bookmarks(user_id)
                    end_time = datetime.datetime.now()
                    times.append((end_time - start_time).total_seconds() * 1000)
                self.test_results["static_read_tests"].append(
                    {
                        "test_name": "Получение закладок "
                        "пользователя (с прогревом кэша)",
                        "avg_time_ms": sum(times) / len(times) if times else 0,
                        "min_time_ms": min(times) if times else 0,
                        "max_time_ms": max(times) if times else 0,
                        "iterations": len(times),
                    }
                )
                await self.cache_repo.invalidate_user_bookmarks(user_id)
            else:
                logger.warning("Не удалось получить случайный user_id для теста.")

        if self.config.cache_warmup_enabled:
            logger.info("Тест: Получение статистики фильма (с прогревом кэша)")
            movie_id = await self.db_repo.get_random_movie_id()
            if movie_id:
                await self._warmup_movie_stats_cache(movie_id)
                times = []
                for _ in range(self.config.num_iterations_per_test):
                    start_time = datetime.datetime.now()
                    await self.cache_repo.get_movie_stats(movie_id)
                    end_time = datetime.datetime.now()
                    times.append((end_time - start_time).total_seconds() * 1000)
                self.test_results["static_read_tests"].append(
                    {
                        "test_name": "Получение статистики фильма (с прогревом кэша)",
                        "avg_time_ms": sum(times) / len(times) if times else 0,
                        "min_time_ms": min(times) if times else 0,
                        "max_time_ms": max(times) if times else 0,
                        "iterations": len(times),
                    }
                )
                await self.cache_repo.invalidate_movie_stats(movie_id)
            else:
                logger.warning("Не удалось получить случайный movie_id для теста.")

        logger.info("Тесты статического чтения завершены.")

    async def run_realtime_tests(self):
        logger.info("Запуск тестов реального времени...")
        if not self.config.run_realtime_tests:
            logger.info("Тесты реального времени отключены в конфигурации.")
            return

        logger.info("Тест: Добавление лайка фильму")
        user_id_task = self.db_repo.get_random_user_id()
        movie_id_task = self.db_repo.get_random_movie_id()
        user_id = await user_id_task
        movie_id = await movie_id_task
        if user_id and movie_id:
            times = []
            for i in range(self.config.num_iterations_per_test):
                rating = i % 11  # rating от 0 до 10
                like = Like(
                    user_id=user_id,
                    movie_id=movie_id,
                    rating=rating,
                    timestamp=datetime.datetime.now(),
                )
                start_time = datetime.datetime.now()
                await self.db_repo.add_or_update_like(like)
                end_time = datetime.datetime.now()
                times.append((end_time - start_time).total_seconds() * 1000)
                await self.cache_repo.invalidate_user_likes(user_id)
                await self.cache_repo.invalidate_movie_stats(movie_id)
            self.test_results["realtime_tests"].append(
                {
                    "test_name": "Добавление лайка фильму",
                    "avg_time_ms": sum(times) / len(times) if times else 0,
                    "min_time_ms": min(times) if times else 0,
                    "max_time_ms": max(times) if times else 0,
                    "iterations": len(times),
                }
            )
        else:
            logger.warning("Не удалось получить user_id или movie_id для теста.")

        logger.info("Тест: Добавление закладки")
        user_id_task = self.db_repo.get_random_user_id()
        movie_id_task = self.db_repo.get_random_movie_id()
        user_id = await user_id_task
        movie_id = await movie_id_task
        if user_id and movie_id:
            times = []
            for _ in range(self.config.num_iterations_per_test):
                bookmark = Bookmark(
                    user_id=user_id,
                    movie_id=movie_id,
                    timestamp=datetime.datetime.now(),
                )
                start_time = datetime.datetime.now()
                await self.db_repo.add_bookmark(bookmark)
                end_time = datetime.datetime.now()
                times.append((end_time - start_time).total_seconds() * 1000)
                # Инвалидируем кэш после каждого добавления
                await self.cache_repo.invalidate_user_bookmarks(user_id)
            self.test_results["realtime_tests"].append(
                {
                    "test_name": "Добавление закладки",
                    "avg_time_ms": sum(times) / len(times) if times else 0,
                    "min_time_ms": min(times) if times else 0,
                    "max_time_ms": max(times) if times else 0,
                    "iterations": len(times),
                }
            )
        else:
            logger.warning("Не удалось получить user_id или movie_id для теста.")

        logger.info("Тест: Добавление лайка к рецензии")
        review_cursor = (
            self.db_repo.db["reviews"].find({}).limit(1).skip(random.randint(0, 1000))
        )
        review_doc = await review_cursor.to_list(length=1)
        if review_doc:
            review_id = str(review_doc[0]["_id"])
            user_id_task = self.db_repo.get_random_user_id()
            user_id = await user_id_task
            if user_id:
                times = []
                for i in range(self.config.num_iterations_per_test):
                    rating = i % 11  # rating от 0 до 10
                    review_like = ReviewLike(
                        user_id=user_id,
                        review_id=review_id,
                        rating=rating,
                        timestamp=datetime.datetime.now(),
                    )
                    start_time = datetime.datetime.now()
                    await self.db_repo.add_or_update_review_like(review_like)
                    end_time = datetime.datetime.now()
                    times.append((end_time - start_time).total_seconds() * 1000)
                self.test_results["realtime_tests"].append(
                    {
                        "test_name": "Добавление лайка к рецензии",
                        "avg_time_ms": sum(times) / len(times) if times else 0,
                        "min_time_ms": min(times) if times else 0,
                        "max_time_ms": max(times) if times else 0,
                        "iterations": len(times),
                    }
                )
            else:
                logger.warning(
                    "Не удалось получить user_id для теста лайка к рецензии."
                )
        else:
            logger.warning("Не удалось получить случайную рецензию для теста.")

        logger.info("Тесты реального времени завершены.")

    async def run(self):
        logger.info("=== ЗАПУСК БЕНЧМАРКА MONGODB + REDIS ===")
        try:
            await self._setup_dependencies()
            logger.info("Генерация тестовых данных...")
            await self.data_generator.generate()
            logger.info("Генерация тестовых данных завершена.")
            await self.run_static_read_tests()
            await self.run_realtime_tests()
        except Exception as e:
            logger.error(f"Ошибка во время выполнения бенчмарка: {e}", exc_info=True)
        finally:
            await self._teardown_dependencies()
        logger.info("=== ЗАПУСК БЕНЧМАРКА ЗАВЕРШЕН ===")

    async def _warmup_user_likes_cache(self, user_id: uuid.UUID):
        """Получает лайки пользователя из БД и прогревает кэш."""
        logger.debug(f"Прогрев кэша лайков для пользователя {user_id}")
        # 1. Получить лайки пользователя из БД
        likes_from_db = (
            await self.db_repo.db["likes"]
            .find({"user_id": Binary.from_uuid(user_id)})
            .to_list(None)
        )
        # 2. Преобразовать в формат для кэша {movie_id_str: rating}
        likes_dict = {
            str(uuid.UUID(bytes=like_doc["movie_id"])): like_doc["rating"]
            for like_doc in likes_from_db
        }
        # 3. Прогреть кэш
        await self.cache_repo.warm_up_user_likes(user_id, likes_dict)
        logger.debug(
            f"Кэш лайков для пользователя {user_id} прогрет. "
            f"Количество лайков: {len(likes_dict)}"
        )

    async def _warmup_user_bookmarks_cache(self, user_id: uuid.UUID):
        """Получает закладки пользователя из БД и прогревает кэш."""
        logger.debug(f"Прогрев кэша закладок для пользователя {user_id}")
        # 1. Получить закладки пользователя из БД
        bookmarks_from_db = (
            await self.db_repo.db["bookmarks"]
            .find({"user_id": Binary.from_uuid(user_id)})
            .to_list(None)
        )
        # 2. Преобразовать в формат для кэша {set of movie_id_str}
        bookmarks_set = {
            str(uuid.UUID(bytes=bm_doc["movie_id"])) for bm_doc in bookmarks_from_db
        }
        # 3. Прогреть кэш
        await self.cache_repo.warm_up_user_bookmarks(user_id, bookmarks_set)
        logger.debug(
            f"Кэш закладок для пользователя {user_id} прогрет. "
            f"Количество закладок: {len(bookmarks_set)}"
        )

    async def _warmup_movie_stats_cache(self, movie_id: uuid.UUID):
        """Получает статистику фильма из БД и прогревает кэш."""
        logger.debug(f"Прогрев кэша статистики для фильма {movie_id}")
        # 1. Получить статистику фильма из БД
        movie_stats = await self.db_repo.get_movie_stats(movie_id)
        # 2. Прогреть кэш
        await self.cache_repo.warm_up_movie_stats(movie_id, movie_stats)
        logger.debug(f"Кэш статистики для фильма {movie_id} прогрет.")
