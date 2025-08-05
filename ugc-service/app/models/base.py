from datetime import datetime
from uuid import UUID, uuid4

from beanie import Document
from pydantic import Field


class BaseDocument(Document):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime | None = None

    class Settings:
        keep_nulls = False

    def __init__(self, **data):
        super().__init__(**data)
