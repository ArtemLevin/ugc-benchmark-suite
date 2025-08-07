import datetime
import json
import logging
import os
import random
import uuid
from typing import Any, Dict, List

from src.ugc_benchmark_core.benchmark_runner import AbstractBenchmarkRunner
from src.ugc_benchmark_core.entities import Bookmark, Like, ReviewLike, MovieStats, CachedUserLikes, CachedUserBookmarks
from src.implementations.postgres_redis.config import PostgresRedisBenchmarkConfig
from src.implementations.postgres_redis.db_connection import PostgresConnection
from src.implementations.postgres_redis.db_repository import PostgresRepository
from src.implementations.postgres_redis.cache_connection import RedisConnection
from src.implementations.postgres_redis.cache_repository import RedisRepository
from src.implementations.postgres_redis.data_generator import PostgresRedisDataGenerator

logger = logging.getLogger(__name__)

class PostgresRedisBenchmarkRunner(AbstractBenchmarkRunner):
    def __init__(self, config: PostgresRedisBenchmarkConfig):
        super().__init__(config)
        self.config: PostgresRedisBenchmarkConfig = config
        self.results_file_path: str | None = None
        self.test_results: Dict[str, List[Dict[str, Any]]] = {
            "static_read_tests": [],
            "realtime_tests": [],
        }
        self.summary_stats: Dict[str, Any] = {}

    async def _setup_dependencies(self):
        """Инициализация всех зависимостей для PostgreSQL и Redis."""
        logger.info("Инициализация зависимостей для PostgreSQL + Redis...")
        self.db_connection = PostgresConnection(self.config)
        await self.db_connection.connect()
        self.db_repo = PostgresRepository(self.db_connection)

        self.cache_connection = RedisConnection(self.config)
        await self.cache_connection.connect()
        self.cache_repo = RedisRepository(self.cache_connection)

        self.data_generator = PostgresRedisDataGenerator(self.config, self.db_repo)
        logger.info("Зависимости инициализированы.")

    async def _teardown_dependencies(self):
        """Закрытие соединений и сохранение результатов."""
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
            try:
                await self.save_results_to_file()
                logger.info("Метод save_results_to_file вызван.")
            except Exception as e:
                logger.error(
                    f"Неожиданная ошибка при вызове save_results_to_file: {e}",
                    exc_info=True,
                )
            logger.info("=== БЕНЧМАРК ЗАВЕРШЕН (в _teardown_dependencies) ===")

    def collect_summary_stats(self):
        """Собирает сводную статистику бенчмарка."""
        self.summary_stats = {
            "config": {
                "num_users": self.config.num_users,
                "num_movies": self.config.num_movies,
                "likes_per_user": self.config.likes_per_user,
                "bookmarks_per_user": self.config.bookmarks_per_user,
                "reviews_per_user": self.config.reviews_per_user,
                "num_iterations_per_test": self.config.num_iterations_per_test,
                "cache_warmup_enabled": self.config.cache_warmup_enabled,
                "run_static_read_tests": self.config.run_static_read_tests,
                "run_realtime_tests": self.config.run_realtime_tests,
                "force_regenerate": self.config.force_regenerate,
            },
            "run_timestamp": datetime.datetime.now().isoformat(),
        }

    async def save_results_to_file(self):  # noqa: C901
        """Сохраняет результаты бенчмарка в файл."""
        logger.info("--- НАЧАЛО save_results_to_file ---")

        if self.results_file_path is None or not isinstance(self.results_file_path, str) or not self.results_file_path.strip():
            logger.error("Путь к файлу результатов не установлен или некорректен.")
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

            if results_dir and not os.path.exists(results_dir):
                logger.info(f"Попытка создать директорию: '{results_dir}'")
                os.makedirs(results_dir, exist_ok=True)
                logger.info("Директория создана/проверена.")

            logger.info(
                f"Открытие файла '{self.results_file_path}' с кодировкой '{encoding}'..."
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
                    f"Файл результатов подтвержден. "
                    f"Путь: {self.results_file_path}, Размер: {file_size} байт"
                )
            else:
                logger.critical(
                    f"КРИТИЧЕСКАЯ ОШИБКА: "
                    f"Файл результатов НЕ НАЙДЕН по пути: "
                    f"{self.results_file_path} ПОСЛЕ попытки сохранения!"
                )

        except PermissionError as pe:
            logger.error(
                f"Ошибка доступа (PermissionError) "
                f"при сохранении результатов в файл {self.results_file_path}: {pe}",
                exc_info=True,
            )
        except FileNotFoundError as fnfe:
            logger.error(
                f"Ошибка пути к файлу (FileNotFoundError) "
                f"при сохранении результатов: {fnfe}. Путь: {self.results_file_path}",
                exc_info=True,
            )
        except OSError as ose:
            logger.error(
                f"Ошибка ОС (OSError) "
                f"при сохранении результатов в файл {self.results_file_path}: {ose}",
                exc_info=True,
            )
        except Exception as e:
            logger.error(
                f"Неожиданная ошибка (Exception) "
                f"при сохранении результатов в файл {self.results_file_path}: {e}",
                exc_info=True,
            )
        finally:
            logger.info("--- КОНЕЦ save_results_to_file ---")

    async def run_static_read_tests(self):  # noqa: C901
        """Выполняет тесты статического чтения."""
        logger.info("Запуск тестов статического чтения...")
        if not self.config.run_static_read_tests:
            logger.info("Тесты статического чтения отключены в конфигурации.")
            return

        test_user_id = await self.db_repo.get_random_user_id()
        test_movie_id = await self.db_repo.get_random_movie_id()
        if not test_user_id or not test_movie_id:
            logger.error("Не удалось получить тестовые ID пользователей/фильмов для статических тестов.")
            return

        if self.config.cache_warmup_enabled:
            logger.info("Тест: Получение лайков пользователя (с прогревом кэша)")
            user_id = test_user_id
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
            user_id = test_user_id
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
            movie_id = test_movie_id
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
        """Выполняет тесты реального времени."""
        logger.info("Запуск тестов реального времени...")
        if not self.config.run_realtime_tests:
            logger.info("Тесты реального времени отключены в конфигурации.")
            return

        # Получаем ID для тестов
        test_user_id = await self.db_repo.get_random_user_id()
        test_movie_id = await self.db_repo.get_random_movie_id()
        if not test_user_id or not test_movie_id:
            logger.error("Не удалось получить тестовые ID пользователей/фильмов для тестов реального времени.")
            return

        logger.info("Тест: Добавление лайка фильму")
        user_id = test_user_id
        movie_id = test_movie_id
        if user_id and movie_id:
            times = []
            for i in range(self.config.num_iterations_per_test):
                rating = i % 11
                like = Like(
                    user_id=user_id,
                    movie_id=movie_id,
                    rating=rating,
                    timestamp=datetime.datetime.utcnow(),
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
        user_id = test_user_id
        movie_id = test_movie_id
        if user_id and movie_id:
            times = []
            for _ in range(self.config.num_iterations_per_test):
                bookmark = Bookmark(
                    user_id=user_id,
                    movie_id=movie_id,
                    timestamp=datetime.datetime.utcnow(),
                )
                start_time = datetime.datetime.now()
                await self.db_repo.add_bookmark(bookmark)
                end_time = datetime.datetime.now()
                times.append((end_time - start_time).total_seconds() * 1000)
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

        random_review_id = None
        async with self.db_repo.pool.acquire() as conn:
            row = await conn.fetchrow("SELECT id FROM reviews ORDER BY RANDOM() LIMIT 1")
            if row:
                random_review_id = uuid.UUID(str(row['id']))

        if random_review_id and user_id:
            times = []
            for i in range(self.config.num_iterations_per_test):
                rating = i % 11
                review_like = ReviewLike(
                    user_id=user_id,
                    review_id=random_review_id,
                    rating=rating,
                    timestamp=datetime.datetime.utcnow(),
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
            logger.warning("Не удалось получить user_id или review_id для теста лайка к рецензии.")

        logger.info("Тесты реального времени завершены.")

    async def run(self):
        """Основной метод для запуска всего бенчмарка."""
        logger.info("=== ЗАПУСК БЕНЧМАРКА POSTGRESQL + REDIS ===")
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
        async with self.db_repo.pool.acquire() as conn:
            likes_from_db_rows = await conn.fetch(
                "SELECT movie_id, rating FROM likes WHERE user_id = $1", user_id
            )
        # 2. Преобразовать в формат для кэша {movie_id_str: rating}
        likes_dict = {
            str(row["movie_id"]): row["rating"] for row in likes_from_db_rows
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
        async with self.db_repo.pool.acquire() as conn:
            bookmarks_from_db_rows = await conn.fetch(
                "SELECT movie_id FROM bookmarks WHERE user_id = $1", user_id
            )
        # 2. Преобразовать в формат для кэша {set of movie_id_str}
        bookmarks_set = {
            str(row["movie_id"]) for row in bookmarks_from_db_rows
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
