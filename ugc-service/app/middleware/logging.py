import time
from contextlib import asynccontextmanager

import structlog
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = structlog.get_logger()


@asynccontextmanager
async def request_logging_context(request: Request):
    start_time = time.time()

    logger.info(
        "Request started",
        method=request.method,
        url=str(request.url),
        client_host=request.client.host if request.client else None,
        headers=dict(request.headers),
    )

    try:
        yield start_time
    except Exception as e:
        logger.error(
            "Request failed",
            method=request.method,
            url=str(request.url),
            error=str(e),
            duration=time.time() - start_time,
        )
        raise e


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        async with request_logging_context(request) as start_time:
            response = await call_next(request)

            logger.info(
                "Request completed",
                method=request.method,
                url=str(request.url),
                status_code=response.status_code,
                duration=time.time() - start_time,
            )

            return response
