from __future__ import annotations

from datetime import datetime
from uuid import UUID

from app.schemas.common import APIModel
from pydantic import Field, IPvAnyAddress


class NetworkNodeOut(APIModel):
    node_id: UUID
    node_type: str
    name: str
    location: str | None
    mgmt_ip: IPvAnyAddress | None
    status: str
    created_at: datetime
    updated_at: datetime


class DevicePortOut(APIModel):
    port_id: UUID
    node_id: UUID
    port_name: str
    port_type: str
    status: str
    speed_mbps: int | None
    created_at: datetime
    updated_at: datetime


class ConnectionOut(APIModel):
    connection_id: UUID
    from_port_id: UUID
    to_port_id: UUID
    link_type: str
    status: str
    created_at: datetime


class OutageOut(APIModel):
    outage_id: UUID
    title: str
    status: str
    started_at: datetime
    ended_at: datetime | None
    description: str | None
    ticket_id: UUID | None
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime


class OutageListOut(APIModel):
    items: list[OutageOut]
    total: int
    limit: int
    offset: int


class OutageCreate(APIModel):
    title: str
    description: str | None = None
    status: str = 'investigating'
    ticket_id: UUID | None = None
    node_ids: list[UUID] = Field(default_factory=list)


class OutageUpdate(APIModel):
    title: str | None = None
    description: str | None = None
    status: str | None = None
    ended_at: datetime | None = None
    node_ids: list[UUID] | None = None
