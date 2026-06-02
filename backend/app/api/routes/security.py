from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps.auth import require_roles
from app.db.deps import get_db

router = APIRouter()


@router.get('/permissions')
def permissions(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin')),
):
    rows = db.execute(text('SELECT * FROM auth.v_role_permission_matrix')).mappings().all()
    return [dict(r) for r in rows]


@router.get('/posture')
def security_posture(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin')),
):
    rows = db.execute(text('SELECT * FROM reporting.v_security_posture ORDER BY metric')).mappings().all()
    return [dict(r) for r in rows]


@router.get('/naming-audit')
def naming_audit(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'engineer')),
):
    query = text("""
        SELECT table_schema, table_name,
               CASE WHEN table_schema='sc_ispn' AND table_name LIKE 'tb_%' THEN 'ok' ELSE 'review' END AS naming_status
        FROM information_schema.views
        WHERE table_schema='sc_ispn'
        ORDER BY table_name
    """)
    return [dict(r) for r in db.execute(query).mappings().all()]
