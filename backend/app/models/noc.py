from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import ENUM, INET, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


NodeTypeEnum = ENUM(
    'pop', 'olt', 'switch', 'router', 'server', 'other',
    name='node_type',
    schema='noc',
    create_type=False,
)
NodeStatusEnum = ENUM(
    'up', 'degraded', 'down', 'maintenance',
    name='node_status',
    schema='noc',
    create_type=False,
)
PortTypeEnum = ENUM(
    'ethernet', 'pon', 'sfp', 'other',
    name='port_type',
    schema='noc',
    create_type=False,
)
PortStatusEnum = ENUM(
    'up', 'down', 'disabled', 'errdisabled',
    name='port_status',
    schema='noc',
    create_type=False,
)
LinkTypeEnum = ENUM(
    'uplink', 'access', 'trunk', 'backhaul', 'other',
    name='link_type',
    schema='noc',
    create_type=False,
)
OutageStatusEnum = ENUM(
    'investigating', 'identified', 'monitoring', 'resolved',
    name='outage_status',
    schema='noc',
    create_type=False,
)


class NetworkNode(Base):
    __tablename__ = "network_node"
    __table_args__ = {"schema": "noc"}

    node_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    node_type: Mapped[str] = mapped_column(NodeTypeEnum)
    name: Mapped[str] = mapped_column(String, unique=True, index=True)
    location: Mapped[str | None] = mapped_column(String, nullable=True)
    mgmt_ip: Mapped[str | None] = mapped_column(INET, nullable=True)
    status: Mapped[str] = mapped_column(NodeStatusEnum, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    ports: Mapped[list["DevicePort"]] = relationship(back_populates="node")


class DevicePort(Base):
    __tablename__ = "device_port"
    __table_args__ = {"schema": "noc"}

    port_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    node_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("noc.network_node.node_id", ondelete="RESTRICT"), index=True)

    port_name: Mapped[str] = mapped_column(String)
    port_type: Mapped[str] = mapped_column(PortTypeEnum)
    status: Mapped[str] = mapped_column(PortStatusEnum, index=True)
    speed_mbps: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    node: Mapped[NetworkNode] = relationship(back_populates="ports")


class Connection(Base):
    __tablename__ = "connection"
    __table_args__ = {"schema": "noc"}

    connection_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    from_port_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("noc.device_port.port_id", ondelete="RESTRICT"), index=True)
    to_port_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("noc.device_port.port_id", ondelete="RESTRICT"), index=True)

    link_type: Mapped[str] = mapped_column(LinkTypeEnum)
    status: Mapped[str] = mapped_column(PortStatusEnum)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class Outage(Base):
    __tablename__ = 'outage'
    __table_args__ = {'schema': 'noc'}

    outage_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(OutageStatusEnum, index=True)

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    description: Mapped[str | None] = mapped_column(String, nullable=True)
    ticket_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('support.ticket.ticket_id', ondelete='RESTRICT'), nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey('auth.user_account.user_id', ondelete='RESTRICT'), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class OutageNode(Base):
    __tablename__ = 'outage_node'
    __table_args__ = {'schema': 'noc'}

    outage_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('noc.outage.outage_id', ondelete='RESTRICT'), primary_key=True)
    node_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('noc.network_node.node_id', ondelete='RESTRICT'), primary_key=True)
