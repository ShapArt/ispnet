from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps.auth import require_roles
from app.db.deps import get_db
from app.models.notification import OutboxEvent

router = APIRouter()


@router.get("/outbox")
def list_outbox(
    status: str | None = Query(default=None, pattern="^(pending|processing|sent|failed)$"),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles("admin")),
):
    stmt = select(OutboxEvent)
    if status:
        stmt = stmt.where(OutboxEvent.status == status)
    rows = db.execute(stmt.order_by(OutboxEvent.created_at.desc()).limit(limit)).scalars().all()
    return rows


@router.post("/outbox/{event_id}/mark-sent")
def mark_outbox_sent(
    event_id: UUID,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles("admin")),
):
    event = db.get(OutboxEvent, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Outbox event not found")
    event.status = "sent"
    db.commit()
    return {"ok": True}
