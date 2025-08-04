from uuid import UUID
from pydantic import Field
from app.models.base import BaseDocument


class Review(BaseDocument):
    user_id: UUID = Field(...)
    film_id: UUID = Field(...)
    title: str = Field(..., max_length=200)
    content: str = Field(..., max_length=5000)
    rating: int | None = Field(None, ge=0, le=10)

    class Settings:
        name = "reviews"
        indexes = [
            "user_id",
            "film_id",
            [("user_id", 1), ("film_id", 1)]
        ]