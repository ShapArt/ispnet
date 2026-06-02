from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import ENUM, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


ServiceTypeEnum = ENUM(
    'internet', 'tv', 'ip_telephony', 'static_ip', 'equipment_rent', 'other',
    name='service_type',
    schema='billing',
    create_type=False,
)
InvoiceStatusEnum = ENUM(
    'draft', 'issued', 'paid', 'overdue', 'canceled',
    name='invoice_status',
    schema='billing',
    create_type=False,
)
InvoiceItemTypeEnum = ENUM(
    'tariff', 'service', 'penalty', 'adjustment',
    name='invoice_item_type',
    schema='billing',
    create_type=False,
)
PaymentMethodEnum = ENUM(
    'card', 'bank_transfer', 'cash', 'other',
    name='payment_method',
    schema='billing',
    create_type=False,
)
AdjustmentTypeEnum = ENUM(
    'credit', 'debit',
    name='adjustment_type',
    schema='billing',
    create_type=False,
)


class Tariff(Base):
    __tablename__ = "tariff"
    __table_args__ = {"schema": "billing"}

    tariff_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String, unique=True, index=True)
    name: Mapped[str] = mapped_column(String)
    monthly_fee: Mapped[float] = mapped_column(Numeric(12, 2))
    speed_down_mbps: Mapped[int] = mapped_column(Integer)
    speed_up_mbps: Mapped[int] = mapped_column(Integer)
    connection_fee: Mapped[float] = mapped_column(Numeric(12, 2))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class Service(Base):
    __tablename__ = "service"
    __table_args__ = {"schema": "billing"}

    service_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String, unique=True, index=True)
    name: Mapped[str] = mapped_column(String)
    service_type: Mapped[str] = mapped_column(ServiceTypeEnum)
    monthly_fee: Mapped[float] = mapped_column(Numeric(12, 2))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class Account(Base):
    __tablename__ = "account"
    __table_args__ = {"schema": "billing"}

    account_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("crm.customer.customer_id", ondelete="RESTRICT"), unique=True, index=True)
    currency: Mapped[str] = mapped_column(String, default="RUB")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    invoices: Mapped[list["Invoice"]] = relationship(back_populates="account")


class Invoice(Base):
    __tablename__ = "invoice"
    __table_args__ = {"schema": "billing"}

    invoice_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    account_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("billing.account.account_id", ondelete="RESTRICT"), index=True)

    period_start: Mapped[date] = mapped_column(Date)
    period_end: Mapped[date] = mapped_column(Date)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    due_at: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(InvoiceStatusEnum, index=True)
    total_amount: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    account: Mapped[Account] = relationship(back_populates="invoices")
    items: Mapped[list["InvoiceItem"]] = relationship(back_populates="invoice")


class InvoiceItem(Base):
    __tablename__ = "invoice_item"
    __table_args__ = {"schema": "billing"}

    invoice_item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("billing.invoice.invoice_id", ondelete="RESTRICT"), index=True)

    item_type: Mapped[str] = mapped_column(InvoiceItemTypeEnum)
    description: Mapped[str] = mapped_column(Text)
    qty: Mapped[int] = mapped_column(Integer, default=1)
    amount: Mapped[float] = mapped_column(Numeric(12, 2))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    invoice: Mapped[Invoice] = relationship(back_populates="items")


class Payment(Base):
    __tablename__ = "payment"
    __table_args__ = {"schema": "billing"}

    payment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    account_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("billing.account.account_id", ondelete="RESTRICT"), index=True)
    invoice_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("billing.invoice.invoice_id", ondelete="RESTRICT"), nullable=True, index=True)

    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    amount: Mapped[float] = mapped_column(Numeric(12, 2))
    method: Mapped[str] = mapped_column(PaymentMethodEnum)
    idempotency_key: Mapped[str | None] = mapped_column(String, nullable=True)
    ext_ref: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class Adjustment(Base):
    __tablename__ = 'adjustment'
    __table_args__ = {'schema': 'billing'}

    adjustment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    account_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('billing.account.account_id', ondelete='RESTRICT'), index=True)
    invoice_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('billing.invoice.invoice_id', ondelete='RESTRICT'), nullable=True, index=True)

    adjustment_type: Mapped[str] = mapped_column(AdjustmentTypeEnum)
    amount: Mapped[float] = mapped_column(Numeric(12, 2))
    reason: Mapped[str] = mapped_column(Text)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('auth.user_account.user_id', ondelete='RESTRICT'), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
