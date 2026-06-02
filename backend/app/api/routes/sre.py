from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps.auth import require_roles
from app.db.deps import get_db

router = APIRouter()


@router.get('/runbooks')
def runbooks(db: Session = Depends(get_db), roles=Depends(require_roles('admin', 'engineer', 'operator'))):
    rows = db.execute(text('SELECT * FROM sre.runbook ORDER BY severity DESC, runbook_code')).mappings().all()
    return [dict(r) for r in rows]


@router.get('/principal-dashboard')
def principal_dashboard(db: Session = Depends(get_db), roles=Depends(require_roles('admin', 'engineer', 'operator'))):
    rows = db.execute(text('SELECT * FROM analytics.v_principal_dashboard ORDER BY metric')).mappings().all()
    return [dict(r) for r in rows]


@router.get('/customer-impact')
def customer_impact(db: Session = Depends(get_db), roles=Depends(require_roles('admin', 'engineer', 'operator'))):
    rows = db.execute(text('SELECT * FROM noc.v_customer_impact_map')).mappings().all()
    return [dict(r) for r in rows]
