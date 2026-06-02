from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps.auth import require_roles
from app.db.deps import get_db
from app.models.crm import Connection as CrmConnection, Contract
from app.schemas.contract import ConnectionOut, ContractListOut, ContractOut

router = APIRouter()


@router.get('', response_model=ContractListOut)
def list_contracts(
    status: str | None = Query(default=None),
    customer_id: UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator')),
) -> ContractListOut:
    stmt = select(Contract)
    if status:
        stmt = stmt.where(Contract.status == status)
    if customer_id:
        stmt = stmt.where(Contract.customer_id == customer_id)

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    items = db.execute(stmt.order_by(Contract.created_at.desc()).limit(limit).offset(offset)).scalars().all()
    return ContractListOut(items=items, total=total, limit=limit, offset=offset)


@router.get('/{contract_id}', response_model=ContractOut)
def get_contract(
    contract_id: UUID,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator')),
) -> ContractOut:
    obj = db.get(Contract, contract_id)
    if not obj:
        raise HTTPException(status_code=404, detail='Contract not found')
    return obj


@router.get('/{contract_id}/connections', response_model=list[ConnectionOut])
def list_contract_connections(
    contract_id: UUID,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator', 'engineer')),
) -> list[ConnectionOut]:
    # contract existence check
    obj = db.get(Contract, contract_id)
    if not obj:
        raise HTTPException(status_code=404, detail='Contract not found')

    return db.execute(select(CrmConnection).where(CrmConnection.contract_id == contract_id).order_by(CrmConnection.created_at.desc())).scalars().all()
