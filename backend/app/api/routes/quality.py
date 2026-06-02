from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps.auth import require_roles
from app.db.deps import get_db

router = APIRouter()


@router.get('/release-readiness')
def release_readiness(db: Session = Depends(get_db), roles=Depends(require_roles('admin', 'engineer'))):
    rows = db.execute(text('SELECT * FROM qa.v_release_readiness')).mappings().all()
    return [dict(r) for r in rows]


@router.get('/gates')
def quality_gates(db: Session = Depends(get_db), roles=Depends(require_roles('admin', 'engineer'))):
    rows = db.execute(text('SELECT * FROM qa.quality_gate ORDER BY gate_code')).mappings().all()
    return [dict(r) for r in rows]
