from __future__ import annotations

from datetime import datetime
from uuid import UUID

from app.schemas.common import APIModel
from pydantic import BaseModel, Field


class TicketCreate(BaseModel):
    customer_id: UUID | None = None
    contract_id: UUID | None = None
    channel: str = Field(default='web')
    category: str
    priority: str = Field(default='normal')
    subject: str
    description: str | None = None


class TicketUpdate(BaseModel):
    status: str | None = None
    priority: str | None = None
    assigned_to: UUID | None = None
    description: str | None = None


class TicketOut(APIModel):
    ticket_id: UUID
    customer_id: UUID | None
    contract_id: UUID | None
    created_by: UUID | None
    assigned_to: UUID | None
    channel: str
    category: str
    priority: str
    status: str
    subject: str
    description: str | None
    sla_minutes: int
    opened_at: datetime
    resolved_at: datetime | None
    created_at: datetime
    updated_at: datetime


class TicketCommentCreate(BaseModel):
    body: str


class TicketCommentOut(APIModel):
    comment_id: UUID
    ticket_id: UUID
    author_user_id: UUID | None
    body: str
    created_at: datetime


class TicketListOut(APIModel):
    items: list[TicketOut]
    total: int
    limit: int
    offset: int
