from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, Text
from sqlalchemy.dialects.postgresql import ENUM, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


TicketChannelEnum = ENUM(
    'web', 'phone', 'email', 'chat', 'other',
    name='ticket_channel',
    schema='support',
    create_type=False,
)
TicketCategoryEnum = ENUM(
    'connection', 'billing', 'outage', 'equipment', 'other',
    name='ticket_category',
    schema='support',
    create_type=False,
)
TicketPriorityEnum = ENUM(
    'low', 'normal', 'high', 'critical',
    name='ticket_priority',
    schema='support',
    create_type=False,
)
TicketStatusEnum = ENUM(
    'new', 'in_progress', 'waiting_customer', 'resolved', 'closed',
    name='ticket_status',
    schema='support',
    create_type=False,
)


class Ticket(Base):
    __tablename__ = "ticket"
    __table_args__ = {"schema": "support"}

    ticket_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("crm.customer.customer_id", ondelete="RESTRICT"), nullable=True, index=True)
    contract_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("crm.contract.contract_id", ondelete="RESTRICT"), nullable=True)

    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("auth.user_account.user_id", ondelete="RESTRICT"), nullable=True)
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("auth.user_account.user_id", ondelete="RESTRICT"), nullable=True, index=True)

    # PostgreSQL columns are native ENUMs. If these are declared as String, SQLAlchemy
    # sends UPDATE support.ticket SET status=$1::VARCHAR, and PostgreSQL refuses to cast
    # varchar to support.ticket_status implicitly. Keep model types aligned with DB DDL.
    channel: Mapped[str] = mapped_column(TicketChannelEnum, default='web')
    category: Mapped[str] = mapped_column(TicketCategoryEnum)
    priority: Mapped[str] = mapped_column(TicketPriorityEnum, default='normal')
    status: Mapped[str] = mapped_column(TicketStatusEnum, index=True, default='new')

    subject: Mapped[str] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sla_minutes: Mapped[int] = mapped_column(Integer, default=1440)

    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    comments: Mapped[list["TicketComment"]] = relationship(back_populates="ticket")


class TicketComment(Base):
    __tablename__ = "ticket_comment"
    __table_args__ = {"schema": "support"}

    comment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("support.ticket.ticket_id", ondelete="RESTRICT"), index=True)
    author_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("auth.user_account.user_id", ondelete="RESTRICT"), nullable=True)

    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    ticket: Mapped[Ticket] = relationship(back_populates="comments")


class TicketEvent(Base):
    __tablename__ = 'ticket_event'
    __table_args__ = {'schema': 'support'}

    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('support.ticket.ticket_id', ondelete='RESTRICT'), index=True)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('auth.user_account.user_id', ondelete='RESTRICT'), nullable=True)

    event_type: Mapped[str] = mapped_column(Text, index=True)
    old_value: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    new_value: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
