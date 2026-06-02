from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class APIModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class HealthOut(APIModel):
    status: str
    time: datetime


class Pagination(APIModel):
    total: int
    limit: int
    offset: int
