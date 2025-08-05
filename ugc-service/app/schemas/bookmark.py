from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class BookmarkBase(BaseModel):
    user_id: UUID = Field(...)
    film_id: UUID = Field(...)


class BookmarkCreate(BookmarkBase):
    pass


class BookmarkUpdate(BaseModel):
    pass


class BookmarkInDB(BookmarkBase):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True


class BookmarkResponse(BookmarkInDB):
    pass
