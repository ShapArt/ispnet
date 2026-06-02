from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps.auth import require_roles
from app.db.deps import get_db
from app.models.crm import Customer
from app.schemas.customer import CustomerCreate, CustomerListOut, CustomerOut, CustomerUpdate
from app.utils.audit import write_audit

router = APIRouter()


@router.get("", response_model=CustomerListOut)
def list_customers(
    q: str | None = Query(default=None, description="Search by name/phone/email"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator')),
) -> CustomerListOut:
    stmt = select(Customer).where(Customer.deleted_at.is_(None))
    if q:
        like = f"%{q}%"
        stmt = stmt.where(
            (Customer.full_name.ilike(like))
            | (Customer.phone.ilike(like))
            | (Customer.email.ilike(like))
        )

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    items = db.execute(stmt.order_by(Customer.full_name).limit(limit).offset(offset)).scalars().all()
    return CustomerListOut(items=items, total=total, limit=limit, offset=offset)


@router.post("", response_model=CustomerOut, status_code=201)
def create_customer(
    payload: CustomerCreate,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator')),
):
    user, _roles = user_roles

    # simple domain validation: business fields
    if payload.customer_type == 'business' and not (payload.legal_name and payload.inn):
        raise HTTPException(status_code=422, detail="Business customer requires legal_name and inn")

    obj = Customer(
        customer_type=payload.customer_type,
        full_name=payload.full_name,
        legal_name=payload.legal_name,
        inn=payload.inn,
        kpp=payload.kpp,
        email=str(payload.email) if payload.email else None,
        phone=payload.phone,
        address=payload.address,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)

    write_audit(
        db,
        actor_user_id=str(user.user_id),
        action='create',
        entity='crm.customer',
        entity_id=str(obj.customer_id),
        details={'full_name': obj.full_name},
    )
    db.commit()

    return obj


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(
    customer_id: UUID,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator')),
):
    obj = db.get(Customer, customer_id)
    if not obj or obj.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return obj


@router.patch("/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: UUID,
    payload: CustomerUpdate,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator')),
):
    user, _roles = user_roles

    obj = db.get(Customer, customer_id)
    if not obj or obj.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Customer not found")

    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(obj, k, v)

    db.commit()
    db.refresh(obj)

    write_audit(
        db,
        actor_user_id=str(user.user_id),
        action='update',
        entity='crm.customer',
        entity_id=str(obj.customer_id),
        details={'changed': list(data.keys())},
    )
    db.commit()

    return obj


@router.delete("/{customer_id}", status_code=204)
def soft_delete_customer(
    customer_id: UUID,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin')),
):
    user, _roles = user_roles

    obj = db.get(Customer, customer_id)
    if not obj or obj.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Customer not found")

    obj.deleted_at = datetime.now(timezone.utc)
    db.commit()

    write_audit(
        db,
        actor_user_id=str(user.user_id),
        action='delete',
        entity='crm.customer',
        entity_id=str(obj.customer_id),
        details={'soft': True},
    )
    db.commit()
