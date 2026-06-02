from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.api.deps.auth import require_roles
from app.db.deps import get_db
from app.models.crm import Customer, CustomerUserLink
from app.models.support import Ticket
from app.schemas.portal import PortalTicketCreate

router = APIRouter()


def _current_customer_id(db: Session, user_id):
    link = db.execute(
        select(CustomerUserLink).where(CustomerUserLink.user_id == user_id)
    ).scalar_one_or_none()
    if not link:
        raise HTTPException(status_code=404, detail="Customer profile is not linked")
    return link.customer_id


@router.get("/me")
def portal_me(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles("customer")),
):
    user, _roles = user_roles
    customer_id = _current_customer_id(db, user.user_id)
    row = db.execute(
        text("""
            SELECT c.customer_id, c.full_name, c.email, c.phone, c.address,
                   COALESCE(MAX(ab.balance), 0) AS current_balance,
                   COUNT(DISTINCT ct.contract_id) FILTER (WHERE ct.status='active') AS active_contracts
            FROM crm.customer c
            LEFT JOIN billing.v_account_balance ab ON ab.customer_id=c.customer_id
            LEFT JOIN crm.contract ct ON ct.customer_id=c.customer_id
            WHERE c.customer_id=:customer_id
            GROUP BY c.customer_id, c.full_name, c.email, c.phone, c.address
        """),
        {"customer_id": str(customer_id)},
    ).mappings().one()
    return dict(row)


@router.get("/invoices")
def portal_invoices(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles("customer")),
):
    user, _roles = user_roles
    customer_id = _current_customer_id(db, user.user_id)
    rows = db.execute(
        text("""
            SELECT i.invoice_id, i.status, i.period_start, i.period_end, i.due_at, i.total_amount
            FROM billing.invoice i
            JOIN billing.account a ON a.account_id=i.account_id
            WHERE a.customer_id=:customer_id
            ORDER BY i.period_start DESC
        """),
        {"customer_id": str(customer_id)},
    ).mappings().all()
    return [dict(r) for r in rows]


@router.get("/tickets")
def portal_tickets(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles("customer")),
):
    user, _roles = user_roles
    customer_id = _current_customer_id(db, user.user_id)
    rows = db.execute(
        text("""
            SELECT ticket_id, subject, status, priority, created_at
            FROM support.ticket
            WHERE customer_id=:customer_id
            ORDER BY created_at DESC
        """),
        {"customer_id": str(customer_id)},
    ).mappings().all()
    return [dict(r) for r in rows]


@router.post("/tickets", status_code=201)
def portal_create_ticket(
    payload: PortalTicketCreate,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles("customer")),
):
    user, _roles = user_roles
    customer_id = _current_customer_id(db, user.user_id)
    customer = db.get(Customer, customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    ticket = Ticket(
        customer_id=customer_id,
        created_by=user.user_id,
        channel="web",
        category=payload.category,
        priority=payload.priority,
        subject=payload.subject,
        description=payload.description,
        sla_minutes=720 if payload.priority in ("high", "critical") else 1440,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return {
        "ticket_id": ticket.ticket_id,
        "subject": ticket.subject,
        "status": ticket.status,
        "priority": ticket.priority,
        "created_at": ticket.created_at,
    }
