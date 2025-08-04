from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    # MongoDB
    MONGODB_URL: str
    MONGODB_DATABASE: str = "ugc_service"

    # Redis
    REDIS_URL: str

    # Jaeger
    JAEGER_HOST: str
    JAEGER_PORT: int = 6831

    # Sentry
    SENTRY_DSN: str | None = None

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
