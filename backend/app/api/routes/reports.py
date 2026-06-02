from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps.auth import require_roles
from app.db.deps import get_db

router = APIRouter()


@router.get("/dashboard")
def dashboard_kpi(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles("admin", "operator", "engineer")),
):
    row = db.execute(text("SELECT * FROM reporting.v_dashboard_kpi")).mappings().one()
    return dict(row)


@router.get("/customer-360")
def customer_360(
    q: str | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles("admin", "operator", "engineer")),
):
    where = ""
    params = {"limit": limit, "offset": offset}
    if q:
        where = "WHERE full_name ILIKE :q OR COALESCE(phone, '') ILIKE :q OR COALESCE(email, '') ILIKE :q"
        params["q"] = f"%{q}%"
    total = db.execute(text(f"SELECT COUNT(*) FROM reporting.v_customer_360 {where}"), params).scalar_one()
    rows = db.execute(
        text(f"""
            SELECT * FROM reporting.v_customer_360
            {where}
            ORDER BY open_tickets DESC, current_balance DESC, full_name
            LIMIT :limit OFFSET :offset
        """),
        params,
    ).mappings().all()
    return {"items": [dict(r) for r in rows], "total": total, "limit": limit, "offset": offset}


@router.get("/ticket-sla")
def ticket_sla_queue(
    state: str | None = Query(default=None, pattern="^(ok|risk|breached|done)$"),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles("admin", "operator", "engineer")),
):
    params = {"limit": limit}
    where = "WHERE sla_state = :state" if state else ""
    if state:
        params["state"] = state
    rows = db.execute(
        text(f"""
            SELECT * FROM support.v_ticket_sla_queue
            {where}
            ORDER BY CASE sla_state WHEN 'breached' THEN 0 WHEN 'risk' THEN 1 WHEN 'ok' THEN 2 ELSE 3 END, due_at
            LIMIT :limit
        """),
        params,
    ).mappings().all()
    return [dict(r) for r in rows]


@router.get("/port-utilization")
def port_utilization(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles("admin", "engineer")),
):
    rows = db.execute(text("SELECT * FROM noc.v_port_utilization ORDER BY name")).mappings().all()
    return [dict(r) for r in rows]
