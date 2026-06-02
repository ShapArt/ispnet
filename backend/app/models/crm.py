from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import ENUM, INET, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


CustomerTypeEnum = ENUM(
    'individual', 'business',
    name='customer_type',
    schema='crm',
    create_type=False,
)
ContractStatusEnum = ENUM(
    'draft', 'active', 'suspended', 'terminated',
    name='contract_status',
    schema='crm',
    create_type=False,
)
CustomerConnectionStatusEnum = ENUM(
    'pending', 'active', 'suspended', 'terminated',
    name='connection_status',
    schema='crm',
    create_type=False,
)


class Customer(Base):
    __tablename__ = "customer"
    __table_args__ = {"schema": "crm"}

    customer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_type: Mapped[str] = mapped_column(CustomerTypeEnum)
    full_name: Mapped[str] = mapped_column(String)
    legal_name: Mapped[str | None] = mapped_column(String, nullable=True)
    inn: Mapped[str | None] = mapped_column(String, nullable=True)
    kpp: Mapped[str | None] = mapped_column(String, nullable=True)
    email: Mapped[str | None] = mapped_column(String, nullable=True)
    phone: Mapped[str | None] = mapped_column(String, nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    contracts: Mapped[list["Contract"]] = relationship(back_populates="customer")


class Contract(Base):
    __tablename__ = "contract"
    __table_args__ = {"schema": "crm"}

    contract_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("crm.customer.customer_id", ondelete="RESTRICT"), index=True)

    contract_no: Mapped[str] = mapped_column(String, unique=True, index=True)
    signed_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(ContractStatusEnum, index=True)
    service_address: Mapped[str] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    customer: Mapped[Customer] = relationship(back_populates="contracts")


class Connection(Base):
    __tablename__ = "connection"
    __table_args__ = {"schema": "crm"}

    connection_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    contract_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("crm.contract.contract_id", ondelete="RESTRICT"), index=True)

    node_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("noc.network_node.node_id", ondelete="RESTRICT"), nullable=True, index=True)
    port_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("noc.device_port.port_id", ondelete="RESTRICT"), nullable=True, index=True)

    ipv4: Mapped[str | None] = mapped_column(INET, nullable=True)
    ipv6: Mapped[str | None] = mapped_column(INET, nullable=True)
    vlan_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    status: Mapped[str] = mapped_column(CustomerConnectionStatusEnum, index=True, default='pending')
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deactivated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class CustomerUserLink(Base):
    __tablename__ = "customer_user_link"
    __table_args__ = {"schema": "crm"}

    customer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("crm.customer.customer_id", ondelete="RESTRICT"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("auth.user_account.user_id", ondelete="RESTRICT"), primary_key=True)
    relation: Mapped[str] = mapped_column(String, default="owner")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
