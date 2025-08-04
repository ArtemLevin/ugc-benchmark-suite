from uuid import UUID
from pydantic import Field, validator
from app.models.base import BaseDocument


class Like(BaseDocument):
    user_id: UUID = Field(...)
    film_id: UUID = Field(...)
    rating: int = Field(..., ge=0, le=10)  # от 0 до 10

    class Settings:
        name = "likes"
        indexes = [
            "user_id",
            "film_id",
            [("user_id", 1), ("film_id", 1)]
        ]

    @validator('rating')
    def validate_rating(cls, v):
        if not 0 <= v <= 10:
            raise ValueError('Rating must be between 0 and 10')
        return v