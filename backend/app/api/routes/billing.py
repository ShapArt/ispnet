from __future__ import annotations

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.api.deps.auth import require_roles
from app.db.deps import get_db
from app.models.billing import Account, Adjustment, Invoice, InvoiceItem, Payment, Service, Tariff
from app.schemas.billing import (
    AdjustmentCreate,
    AdjustmentOut,
    BalanceOut,
    InvoiceListOut,
    InvoiceOut,
    PaymentCreate,
    PaymentOut,
)
from app.schemas.catalog import (
    ServiceCreate,
    ServiceOut,
    ServiceUpdate,
    TariffCreate,
    TariffOut,
    TariffUpdate,
)
from app.utils.audit import write_audit

router = APIRouter()


@router.get("/accounts/{account_id}/balance", response_model=BalanceOut)
def get_balance(
    account_id: UUID,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator')),
) -> BalanceOut:
    val = db.execute(
        text("SELECT billing.fn_account_balance(:id)"),
        {"id": str(account_id)},
    ).scalar_one()
    return BalanceOut(account_id=account_id, balance=float(val))


@router.get("/invoices", response_model=InvoiceListOut)
def list_invoices(
    status: str | None = Query(default=None),
    account_id: UUID | None = Query(default=None),
    due_from: date | None = Query(default=None),
    due_to: date | None = Query(default=None),
    issued_from: date | None = Query(default=None),
    issued_to: date | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator')),
) -> InvoiceListOut:
    stmt = select(Invoice)
    if status:
        stmt = stmt.where(Invoice.status == status)
    if account_id:
        stmt = stmt.where(Invoice.account_id == account_id)
    if due_from:
        stmt = stmt.where(Invoice.due_at >= due_from)
    if due_to:
        stmt = stmt.where(Invoice.due_at <= due_to)
    if issued_from:
        stmt = stmt.where(Invoice.issued_at >= issued_from)
    if issued_to:
        stmt = stmt.where(Invoice.issued_at <= issued_to)

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    invoices = (
        db.execute(stmt.order_by(Invoice.issued_at.desc()).limit(limit).offset(offset))
        .scalars()
        .all()
    )

    # keep list lightweight (no items)
    return InvoiceListOut(items=invoices, total=total, limit=limit, offset=offset)


@router.get("/invoices/{invoice_id}", response_model=InvoiceOut)
def get_invoice(
    invoice_id: UUID,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator')),
) -> InvoiceOut:
    inv = db.get(Invoice, invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")

    items = (
        db.execute(select(InvoiceItem).where(InvoiceItem.invoice_id == invoice_id))
        .scalars()
        .all()
    )
    out = InvoiceOut.model_validate(inv)
    out.items = [
        {
            "invoice_item_id": i.invoice_item_id,
            "item_type": i.item_type,
            "description": i.description,
            "qty": int(i.qty),
            "amount": float(i.amount),
        }
        for i in items
    ]
    return out


@router.post("/invoices/generate", status_code=204)
def generate_invoices(
    period_start: date,
    period_end: date,
    due_at: date,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin')),
):
    user, _roles = user_roles
    db.execute(
        text("CALL billing.sp_generate_invoices(:ps, :pe, :due)"),
        {"ps": period_start, "pe": period_end, "due": due_at},
    )
    db.commit()

    write_audit(
        db,
        actor_user_id=str(user.user_id),
        action='run',
        entity='billing.sp_generate_invoices',
        entity_id=None,
        details={
            'period_start': str(period_start),
            'period_end': str(period_end),
            'due_at': str(due_at),
        },
    )
    db.commit()


@router.post("/accounts/{account_id}/payments", response_model=PaymentOut, status_code=201)
def create_payment(
    account_id: UUID,
    payload: PaymentCreate,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator')),
) -> PaymentOut:
    user, _roles = user_roles

    acc = db.get(Account, account_id)
    if not acc:
        raise HTTPException(status_code=404, detail="Account not found")

    # idempotency
    if payload.idempotency_key:
        existing = db.execute(
            select(Payment)
            .where(Payment.account_id == account_id)
            .where(Payment.idempotency_key == payload.idempotency_key)
        ).scalar_one_or_none()
        if existing:
            return existing

    p = Payment(
        account_id=account_id,
        invoice_id=payload.invoice_id,
        amount=payload.amount,
        method=payload.method,
        idempotency_key=payload.idempotency_key,
    )
    db.add(p)
    db.commit()
    db.refresh(p)

    write_audit(
        db,
        actor_user_id=str(user.user_id),
        action='create',
        entity='billing.payment',
        entity_id=str(p.payment_id),
        details={
            'account_id': str(account_id),
            'invoice_id': str(payload.invoice_id) if payload.invoice_id else None,
        },
    )
    db.commit()

    return p


@router.get('/tariffs', response_model=list[TariffOut])
def list_tariffs(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator')),
) -> list[TariffOut]:
    return db.execute(select(Tariff).order_by(Tariff.name)).scalars().all()


@router.post('/tariffs', response_model=TariffOut, status_code=201)
def create_tariff(
    payload: TariffCreate,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin')),
) -> TariffOut:
    user, _roles = user_roles
    obj = Tariff(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    write_audit(
        db,
        actor_user_id=str(user.user_id),
        action='create',
        entity='billing.tariff',
        entity_id=str(obj.tariff_id),
        details={'code': obj.code},
    )
    db.commit()
    return obj


@router.patch('/tariffs/{tariff_id}', response_model=TariffOut)
def update_tariff(
    tariff_id: UUID,
    payload: TariffUpdate,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin')),
) -> TariffOut:
    user, _roles = user_roles
    obj = db.get(Tariff, tariff_id)
    if not obj:
        raise HTTPException(status_code=404, detail='Tariff not found')
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    write_audit(
        db,
        actor_user_id=str(user.user_id),
        action='update',
        entity='billing.tariff',
        entity_id=str(obj.tariff_id),
        details={'changed': list(data.keys())},
    )
    db.commit()
    return obj


@router.get('/services', response_model=list[ServiceOut])
def list_services(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator')),
) -> list[ServiceOut]:
    return db.execute(select(Service).order_by(Service.name)).scalars().all()


@router.post('/services', response_model=ServiceOut, status_code=201)
def create_service(
    payload: ServiceCreate,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin')),
) -> ServiceOut:
    user, _roles = user_roles
    obj = Service(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    write_audit(
        db,
        actor_user_id=str(user.user_id),
        action='create',
        entity='billing.service',
        entity_id=str(obj.service_id),
        details={'code': obj.code},
    )
    db.commit()
    return obj


@router.patch('/services/{service_id}', response_model=ServiceOut)
def update_service(
    service_id: UUID,
    payload: ServiceUpdate,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin')),
) -> ServiceOut:
    user, _roles = user_roles
    obj = db.get(Service, service_id)
    if not obj:
        raise HTTPException(status_code=404, detail='Service not found')
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    write_audit(
        db,
        actor_user_id=str(user.user_id),
        action='update',
        entity='billing.service',
        entity_id=str(obj.service_id),
        details={'changed': list(data.keys())},
    )
    db.commit()
    return obj


@router.post('/accounts/{account_id}/adjustments', response_model=AdjustmentOut, status_code=201)
def create_adjustment(
    account_id: UUID,
    payload: AdjustmentCreate,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator')),
) -> AdjustmentOut:
    user, _roles = user_roles
    acc = db.get(Account, account_id)
    if not acc:
        raise HTTPException(status_code=404, detail='Account not found')

    obj = Adjustment(
        account_id=account_id,
        invoice_id=payload.invoice_id,
        adjustment_type=payload.adjustment_type,
        amount=payload.amount,
        reason=payload.reason,
        created_by=user.user_id,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)

    write_audit(
        db,
        actor_user_id=str(user.user_id),
        action='create',
        entity='billing.adjustment',
        entity_id=str(obj.adjustment_id),
        details={
            'invoice_id': str(payload.invoice_id) if payload.invoice_id else None,
            'type': payload.adjustment_type,
            'amount': payload.amount,
        },
    )
    db.commit()

    return obj
