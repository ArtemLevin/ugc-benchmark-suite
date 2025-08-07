import os
from contextlib import asynccontextmanager

import sentry_sdk
import structlog
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from app.api.v1.routes import router as api_router
from app.cache.redis_client import RedisManager
from app.config import settings
from app.database import DatabaseManager
from app.logging_config import setup_file_logging
from app.middleware.logging import LoggingMiddleware

if settings.SENTRY_DSN:
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        traces_sample_rate=1.0,
        environment=settings.ENVIRONMENT,
    )

try:
    trace.set_tracer_provider(TracerProvider())
    tracer_provider = trace.get_tracer_provider()

    otlp_exporter = OTLPSpanExporter(
        endpoint=f"{settings.JAEGER_HOST}:4317",
    )

    span_processor = BatchSpanProcessor(otlp_exporter)
    tracer_provider.add_span_processor(span_processor)

    print("Jaeger (OTLP) tracing initialized successfully.")

except Exception as e:
    print(f"Warning: Could not initialize Jaeger (OTLP) tracing: {e}")

structlog.configure(
    processors=[
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.JSONRenderer(),
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Starting application...")

    app.state.db_manager = DatabaseManager(
        settings.MONGODB_URL, settings.MONGODB_DATABASE
    )
    app.state.redis_manager = RedisManager(settings.REDIS_URL)

    async with app.state.db_manager as db_manager:
        async with app.state.redis_manager as redis_manager:
            app.state.db = db_manager
            app.state.redis = redis_manager

            print("Application started successfully")
            yield

    print("Application shutdown completed")


app = FastAPI(
    title="UGC Service API",
    description="API для работы с закладками, лайками и рецензиями",
    version="1.0.0",
    debug=settings.DEBUG,
    lifespan=lifespan,
)

app.add_middleware(LoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")

if os.getenv("LOG_FILE_PATH"):
    setup_file_logging()


@app.get("/health", tags=["health"])
async def health_check():
    return {
        "status": "ok",
        "environment": settings.ENVIRONMENT,
        "database": "connected" if hasattr(app.state, "db") else "disconnected",
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG and settings.ENVIRONMENT == "development",
    )
