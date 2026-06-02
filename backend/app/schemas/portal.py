from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class PortalProfileOut(BaseModel):
    customer_id: UUID
    full_name: str
    email: str | None
    phone: str | None
    address: str | None
    current_balance: float
    active_contracts: int


class PortalInvoiceOut(BaseModel):
    invoice_id: UUID
    status: str
    period_start: str
    period_end: str
    due_at: str
    total_amount: float


class PortalTicketCreate(BaseModel):
    subject: str
    description: str | None = None
    category: str = "connection"
    priority: str = "normal"


class PortalTicketOut(BaseModel):
    ticket_id: UUID
    subject: str
    status: str
    priority: str
    created_at: datetime
