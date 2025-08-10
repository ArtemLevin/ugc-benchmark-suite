import asyncio
from runner import BenchmarkRunner
from config import config


async def main():
    runner = BenchmarkRunner(config)
    await runner.run()


if __name__ == "__main__":
    asyncio.run(main())