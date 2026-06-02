from __future__ import annotations

from datetime import datetime
from uuid import UUID

from app.schemas.common import APIModel
from pydantic import BaseModel, Field


class TariffBase(APIModel):
    code: str = Field(min_length=2, max_length=32, pattern=r'^[A-Z0-9_\-]+$')
    name: str
    monthly_fee: float = Field(ge=0)
    speed_down_mbps: int = Field(gt=0)
    speed_up_mbps: int = Field(gt=0)
    connection_fee: float = Field(ge=0)
    is_active: bool = True


class TariffCreate(TariffBase):
    pass


class TariffUpdate(BaseModel):
    name: str | None = None
    monthly_fee: float | None = Field(default=None, ge=0)
    speed_down_mbps: int | None = Field(default=None, gt=0)
    speed_up_mbps: int | None = Field(default=None, gt=0)
    connection_fee: float | None = Field(default=None, ge=0)
    is_active: bool | None = None


class TariffOut(TariffBase):
    tariff_id: UUID
    created_at: datetime
    updated_at: datetime


class ServiceBase(APIModel):
    code: str = Field(min_length=2, max_length=32, pattern=r'^[A-Z0-9_\-]+$')
    name: str
    service_type: str
    monthly_fee: float = Field(ge=0)
    is_active: bool = True


class ServiceCreate(ServiceBase):
    pass


class ServiceUpdate(BaseModel):
    name: str | None = None
    service_type: str | None = None
    monthly_fee: float | None = Field(default=None, ge=0)
    is_active: bool | None = None


class ServiceOut(ServiceBase):
    service_id: UUID
    created_at: datetime
    updated_at: datetime
