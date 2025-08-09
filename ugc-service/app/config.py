from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    # MongoDB
    MONGODB_URL: str
    MONGODB_DATABASE: str = "ugc_service"

    # Redis
    REDIS_URL: str

    # Jaeger
    JAEGER_HOST: str = "localhost"
    JAEGER_PORT: int = 6831

    # Sentry
    SENTRY_DSN: str | None = None
    SENTRY_DB_USER: str | None = None
    SENTRY_DB_PASSWORD: str | None = None
    SENTRY_DB_NAME: str | None = None
    SENTRY_POSTGRES_HOST: str | None = None
    SENTRY_POSTGRES_PORT: int | None = None
    SENTRY_SECRET_KEY: str | None = None
    SENTRY_REDIS_HOST: str | None = None
    SENTRY_REDIS_PORT: int | None = None
    SENTRY_REDIS_DB: int | None = None
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )


settings = Settings()
