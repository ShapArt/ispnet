from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps.auth import require_roles
from app.db.deps import get_db

router = APIRouter()


@router.get('/data-catalog')
def data_catalog(db: Session = Depends(get_db), roles=Depends(require_roles('admin', 'engineer'))):
    rows = db.execute(text('SELECT * FROM governance.v_data_catalog')).mappings().all()
    return [dict(r) for r in rows]


@router.get('/personal-data-map')
def personal_data_map(db: Session = Depends(get_db), roles=Depends(require_roles('admin'))):
    rows = db.execute(text('SELECT * FROM governance.v_personal_data_map')).mappings().all()
    return [dict(r) for r in rows]


@router.get('/naming-audit')
def dbns884_audit(db: Session = Depends(get_db), roles=Depends(require_roles('admin', 'engineer'))):
    rows = db.execute(text('SELECT * FROM governance.v_dbns884_audit')).mappings().all()
    return [dict(r) for r in rows]
