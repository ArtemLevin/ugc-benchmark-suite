from uuid import UUID
from pydantic import Field
from app.models.base import BaseDocument


class Bookmark(BaseDocument):
    user_id: UUID = Field(...)
    film_id: UUID = Field(...)

    class Settings:
        name = "bookmarks"
        indexes = [
            "user_id",
            "film_id",
            [("user_id", 1), ("film_id", 1)]
        ]