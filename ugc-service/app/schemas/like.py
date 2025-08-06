from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LikeBase(BaseModel):
    user_id: UUID = Field(...)
    film_id: UUID = Field(...)
    rating: int = Field(..., ge=0, le=10)


class LikeCreate(LikeBase):
    pass


class LikeUpdate(BaseModel):
    rating: int = Field(..., ge=0, le=10)


class LikeInDB(LikeBase):
    id: UUID
    created_at: datetime
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class LikeResponse(LikeInDB):
    pass
