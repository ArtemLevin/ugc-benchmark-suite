import asyncio

from config import config
from runner import BenchmarkRunner


async def main():
    runner = BenchmarkRunner(config)
    await runner.run()


if __name__ == "__main__":
    asyncio.run(main())
