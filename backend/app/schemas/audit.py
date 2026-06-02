from __future__ import annotations

from datetime import datetime
from uuid import UUID

from app.schemas.common import APIModel


class AuditLogOut(APIModel):
    audit_id: int
    actor_user_id: UUID | None
    action: str
    entity: str
    entity_id: str | None
    details: dict | None
    created_at: datetime


class AuditLogListOut(APIModel):
    items: list[AuditLogOut]
    total: int
    limit: int
    offset: int
