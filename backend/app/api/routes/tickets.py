from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps.auth import require_roles
from app.db.deps import get_db
from app.models.support import Ticket, TicketComment
from app.schemas.ticket import (
    TicketCommentCreate,
    TicketCommentOut,
    TicketCreate,
    TicketListOut,
    TicketOut,
    TicketUpdate,
)
from app.utils.audit import write_audit

router = APIRouter()


def _sla_deadline(ticket: Ticket) -> datetime:
    return ticket.opened_at + timedelta(minutes=int(ticket.sla_minutes))


@router.get("", response_model=TicketListOut)
def list_tickets(
    status: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    assigned_to: UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator', 'engineer')),
) -> TicketListOut:
    stmt = select(Ticket)
    if status:
        stmt = stmt.where(Ticket.status == status)
    if priority:
        stmt = stmt.where(Ticket.priority == priority)
    if assigned_to:
        stmt = stmt.where(Ticket.assigned_to == assigned_to)

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    items = db.execute(stmt.order_by(Ticket.created_at.desc()).limit(limit).offset(offset)).scalars().all()
    return TicketListOut(items=items, total=total, limit=limit, offset=offset)


@router.post("", response_model=TicketOut, status_code=201)
def create_ticket(
    payload: TicketCreate,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator')),
) -> TicketOut:
    user, _roles = user_roles

    obj = Ticket(
        customer_id=payload.customer_id,
        contract_id=payload.contract_id,
        created_by=user.user_id,
        channel=payload.channel,
        category=payload.category,
        priority=payload.priority,
        status='new',
        subject=payload.subject,
        description=payload.description,
        sla_minutes=1440 if payload.priority in ('low', 'normal') else 720,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)

    write_audit(
        db,
        actor_user_id=str(user.user_id),
        action='create',
        entity='support.ticket',
        entity_id=str(obj.ticket_id),
        details={'subject': obj.subject, 'sla_deadline': _sla_deadline(obj).isoformat()},
    )
    db.commit()

    return obj


@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(
    ticket_id: UUID,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator', 'engineer')),
) -> TicketOut:
    obj = db.get(Ticket, ticket_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return obj


@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(
    ticket_id: UUID,
    payload: TicketUpdate,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator', 'engineer')),
) -> TicketOut:
    user, _roles = user_roles

    obj = db.get(Ticket, ticket_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Ticket not found")

    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(obj, k, v)

    # auto timestamps
    if obj.status in ('resolved', 'closed') and obj.resolved_at is None:
        obj.resolved_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(obj)

    write_audit(
        db,
        actor_user_id=str(user.user_id),
        action='update',
        entity='support.ticket',
        entity_id=str(obj.ticket_id),
        details={'changed': list(data.keys())},
    )
    db.commit()

    return obj


@router.get("/{ticket_id}/comments", response_model=list[TicketCommentOut])
def list_comments(
    ticket_id: UUID,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator', 'engineer')),
):
    ticket = db.get(Ticket, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    items = db.execute(
        select(TicketComment).where(TicketComment.ticket_id == ticket_id).order_by(TicketComment.created_at.asc())
    ).scalars().all()
    return items


@router.post("/{ticket_id}/comments", response_model=TicketCommentOut, status_code=201)
def add_comment(
    ticket_id: UUID,
    payload: TicketCommentCreate,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator', 'engineer')),
):
    user, _roles = user_roles

    ticket = db.get(Ticket, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    obj = TicketComment(ticket_id=ticket_id, author_user_id=user.user_id, body=payload.body)
    db.add(obj)
    db.commit()
    db.refresh(obj)

    write_audit(
        db,
        actor_user_id=str(user.user_id),
        action='create',
        entity='support.ticket_comment',
        entity_id=str(obj.comment_id),
        details={'ticket_id': str(ticket_id)},
    )
    db.commit()

    return obj
