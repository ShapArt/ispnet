from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from app.schemas.common import APIModel


class ContractOut(APIModel):
    contract_id: UUID
    customer_id: UUID
    contract_no: str
    signed_at: date | None
    status: str
    service_address: str
    notes: str | None
    created_at: datetime
    updated_at: datetime


class ContractListOut(APIModel):
    items: list[ContractOut]
    total: int
    limit: int
    offset: int


class ConnectionOut(APIModel):
    connection_id: UUID
    contract_id: UUID
    node_id: UUID | None
    port_id: UUID | None
    ipv4: str | None
    ipv6: str | None
    vlan_id: int | None
    status: str
    activated_at: datetime | None
    deactivated_at: datetime | None
    created_at: datetime
    updated_at: datetime
