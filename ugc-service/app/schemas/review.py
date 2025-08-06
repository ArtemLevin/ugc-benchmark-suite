from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ReviewBase(BaseModel):
    user_id: UUID = Field(...)
    film_id: UUID = Field(...)
    title: str = Field(..., max_length=200)
    content: str = Field(..., max_length=5000)
    rating: int | None = Field(None, ge=0, le=10)


class ReviewCreate(ReviewBase):
    pass


class ReviewUpdate(BaseModel):
    title: str | None = Field(None, max_length=200)
    content: str | None = Field(None, max_length=5000)
    rating: int | None = Field(None, ge=0, le=10)


class ReviewInDB(ReviewBase):
    id: UUID
    created_at: datetime
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class ReviewResponse(ReviewInDB):
    pass
