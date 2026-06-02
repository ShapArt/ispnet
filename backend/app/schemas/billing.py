from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from app.schemas.common import APIModel
from pydantic import BaseModel, Field


class InvoiceItemOut(APIModel):
    invoice_item_id: UUID
    item_type: str
    description: str
    qty: int
    amount: float


class InvoiceOut(APIModel):
    invoice_id: UUID
    account_id: UUID
    period_start: date
    period_end: date
    issued_at: datetime
    due_at: date
    status: str
    total_amount: float
    paid_at: datetime | None
    items: list[InvoiceItemOut] = Field(default_factory=list)


class InvoiceListOut(APIModel):
    items: list[InvoiceOut]
    total: int
    limit: int
    offset: int


class PaymentCreate(BaseModel):
    invoice_id: UUID | None = None
    amount: float = Field(gt=0)
    method: str = Field(default='card')
    idempotency_key: str | None = None


class PaymentOut(APIModel):
    payment_id: UUID
    account_id: UUID
    invoice_id: UUID | None
    paid_at: datetime
    amount: float
    method: str
    idempotency_key: str | None


class BalanceOut(APIModel):
    account_id: UUID
    balance: float


class AdjustmentCreate(BaseModel):
    invoice_id: UUID | None = None
    adjustment_type: str = Field(pattern='^(credit|debit)$')
    amount: float = Field(gt=0)
    reason: str


class AdjustmentOut(APIModel):
    adjustment_id: UUID
    account_id: UUID
    invoice_id: UUID | None
    adjustment_type: str
    amount: float
    reason: str
    created_by: UUID | None
    created_at: datetime
