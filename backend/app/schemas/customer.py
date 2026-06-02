from __future__ import annotations

from datetime import datetime
from uuid import UUID

from app.schemas.common import APIModel
from pydantic import BaseModel, EmailStr, Field


class CustomerBase(APIModel):
    customer_type: str = Field(pattern="^(individual|business)$")
    full_name: str
    legal_name: str | None = None
    inn: str | None = None
    kpp: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    address: str | None = None


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    full_name: str | None = None
    legal_name: str | None = None
    inn: str | None = None
    kpp: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    address: str | None = None


class CustomerOut(CustomerBase):
    customer_id: UUID
    deleted_at: datetime | None
    created_at: datetime
    updated_at: datetime


class CustomerListOut(APIModel):
    items: list[CustomerOut]
    total: int
    limit: int
    offset: int
