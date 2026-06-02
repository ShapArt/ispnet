from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps.auth import require_roles
from app.db.deps import get_db

router = APIRouter()


@router.get('/matrix')
def risk_matrix(db: Session = Depends(get_db), roles=Depends(require_roles('admin', 'engineer'))):
    rows = db.execute(text('SELECT * FROM risk.v_risk_control_matrix')).mappings().all()
    return [dict(r) for r in rows]


@router.get('/controls')
def controls(db: Session = Depends(get_db), roles=Depends(require_roles('admin'))):
    rows = db.execute(text('SELECT * FROM risk.security_control ORDER BY control_code')).mappings().all()
    return [dict(r) for r in rows]
