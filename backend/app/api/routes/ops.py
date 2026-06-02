from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps.auth import require_roles
from app.db.deps import get_db

router = APIRouter()


@router.get('/health-matrix')
def health_matrix(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'engineer')),
):
    rows = db.execute(text('SELECT * FROM ops.v_service_health ORDER BY component')).mappings().all()
    return [dict(r) for r in rows]


@router.get('/jobs')
def job_runs(
    limit: int = 30,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'engineer')),
):
    rows = db.execute(
        text('SELECT * FROM ops.job_run ORDER BY started_at DESC LIMIT :limit'),
        {'limit': limit},
    ).mappings().all()
    return [dict(r) for r in rows]


@router.get('/changes')
def changes(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'engineer')),
):
    rows = db.execute(text('SELECT * FROM ops.change_request ORDER BY created_at DESC')).mappings().all()
    return [dict(r) for r in rows]
