from __future__ import annotations

from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.deps import get_db
from app.utils.audit import write_audit

router = APIRouter()


class PublicLeadCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=180)
    phone: str = Field(min_length=5, max_length=40)
    address: str = Field(min_length=5, max_length=300)
    tariff_code: str = Field(min_length=2, max_length=80)
    source: str = Field(default="public_site", max_length=80)


@router.get("/tariffs")
def public_tariffs(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT code, name, monthly_fee, speed_down_mbps, speed_up_mbps, connection_fee
        FROM billing.tariff
        WHERE is_active = true
        ORDER BY monthly_fee, speed_down_mbps
    """)).mappings().all()
    return [dict(r) for r in rows]


@router.post("/leads", status_code=201)
def create_public_lead(payload: PublicLeadCreate, db: Session = Depends(get_db)):
    row = db.execute(text("""
        INSERT INTO crm.lead_request(full_name, phone, address, tariff_code, source)
        VALUES (:full_name, :phone, :address, :tariff_code, :source)
        RETURNING lead_request_id, status, created_at
    """), payload.model_dump()).mappings().one()
    write_audit(
        db,
        actor_user_id=None,
        action="create",
        entity="crm.lead_request",
        entity_id=str(row["lead_request_id"]),
        details={
            "source": payload.source,
            "tariff_code": payload.tariff_code,
            "status": row["status"],
        },
    )
    db.commit()
    return dict(row)
