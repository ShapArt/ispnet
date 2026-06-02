from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class DashboardKpiOut(BaseModel):
    customers_total: int
    active_contracts: int
    open_tickets: int
    sla_breached: int
    invoice_open_amount: float
    problematic_nodes: int


class Customer360Out(BaseModel):
    customer_id: UUID
    full_name: str
    customer_type: str
    email: str | None
    phone: str | None
    contracts_count: int
    open_tickets: int
    current_balance: float
    connection_status: str | None


class TicketSlaOut(BaseModel):
    ticket_id: UUID
    subject: str
    category: str
    priority: str
    status: str
    opened_at: datetime
    due_at: datetime
    sla_state: str
    customer_name: str | None
    assignee_name: str | None
