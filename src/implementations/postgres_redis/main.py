import asyncio
import logging
import os
from datetime import datetime


from src.ugc_benchmark_core.logger import setup_logger
from src.implementations.postgres_redis.config import PostgresRedisBenchmarkConfig
from src.implementations.postgres_redis.runner import PostgresRedisBenchmarkRunner

setup_logger("ugc_benchmark", level=logging.INFO)
logger = logging.getLogger(__name__)

script_dir = os.path.dirname(os.path.abspath(__file__))
results_dir = os.path.join(script_dir, "benchmark_results")
os.makedirs(results_dir, exist_ok=True)
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
results_file_path = os.path.join(results_dir, f"benchmark_results_{timestamp}.txt")

async def main():
    logger.info("=== ИНИЦИАЛИЗАЦИЯ БЕНЧМАРКА POSTGRESQL + REDIS ===")
    logger.info(f"Результаты будут сохранены в: {results_file_path}")
    logger.info(f"Абсолютный путь к файлу: {os.path.abspath(results_file_path)}")
    logger.info(f"Текущая рабочая директория: {os.getcwd()}")


    config = PostgresRedisBenchmarkConfig()
    runner = PostgresRedisBenchmarkRunner(config)
    runner.results_file_path = results_file_path

    logger.info(
        f"Runner создан. "
        f"Runner.results_file_path установлен в: '{runner.results_file_path}'"
    )

    try:
        await runner.run()
        logger.info("=== БЕНЧМАРК ЗАВЕРШЕН УСПЕШНО ===")
    except Exception as e:
        logger.error(f"Ошибка во время выполнения бенчмарка: {e}", exc_info=True)

if __name__ == "__main__":
    asyncio.run(main())
