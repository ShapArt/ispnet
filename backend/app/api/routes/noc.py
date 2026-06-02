from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps.auth import require_roles
from app.db.deps import get_db
from app.models.noc import Connection, DevicePort, NetworkNode, Outage, OutageNode
from app.schemas.noc import (
    ConnectionOut,
    DevicePortOut,
    NetworkNodeOut,
    OutageCreate,
    OutageListOut,
    OutageOut,
    OutageUpdate,
)
from app.utils.audit import write_audit

router = APIRouter()


@router.get("/nodes", response_model=list[NetworkNodeOut])
def list_nodes(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator', 'engineer')),
) -> list[NetworkNodeOut]:
    return db.execute(select(NetworkNode).order_by(NetworkNode.name)).scalars().all()


@router.get("/nodes/{node_id}", response_model=NetworkNodeOut)
def get_node(
    node_id: UUID,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator', 'engineer')),
) -> NetworkNodeOut:
    n = db.get(NetworkNode, node_id)
    if not n:
        raise HTTPException(status_code=404, detail="Node not found")
    return n


@router.get("/nodes/{node_id}/ports", response_model=list[DevicePortOut])
def list_ports(
    node_id: UUID,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator', 'engineer')),
) -> list[DevicePortOut]:
    n = db.get(NetworkNode, node_id)
    if not n:
        raise HTTPException(status_code=404, detail="Node not found")
    return (
        db.execute(
            select(DevicePort)
            .where(DevicePort.node_id == node_id)
            .order_by(DevicePort.port_name)
        )
        .scalars()
        .all()
    )


@router.get("/connections", response_model=list[ConnectionOut])
def list_connections(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator', 'engineer')),
) -> list[ConnectionOut]:
    return db.execute(select(Connection).order_by(Connection.created_at.desc())).scalars().all()

@router.post('/outages', response_model=OutageOut, status_code=201)
def create_outage(
    payload: OutageCreate,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'engineer')),
) -> OutageOut:
    user, _roles = user_roles
    obj = Outage(
        title=payload.title,
        description=payload.description,
        status=payload.status,
        ticket_id=payload.ticket_id,
        created_by=user.user_id,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)

    node_ids = payload.node_ids
    for nid in node_ids:
        db.add(OutageNode(outage_id=obj.outage_id, node_id=nid))
    db.commit()

    write_audit(
        db,
        actor_user_id=str(user.user_id),
        action='create',
        entity='noc.outage',
        entity_id=str(obj.outage_id),
        details={'status': obj.status, 'nodes': len(node_ids)},
    )
    db.commit()
    return obj


@router.patch('/outages/{outage_id}', response_model=OutageOut)
def update_outage(
    outage_id: UUID,
    payload: OutageUpdate,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'engineer')),
) -> OutageOut:
    user, _roles = user_roles
    obj = db.get(Outage, outage_id)
    if not obj:
        raise HTTPException(status_code=404, detail='Outage not found')

    changed = []
    data = payload.model_dump(exclude_unset=True)
    for field in ['title', 'description', 'status', 'ended_at']:
        if field in data:
            setattr(obj, field, data[field])
            changed.append(field)

    if 'node_ids' in data:
        # replace mapping
        db.execute(
            OutageNode.__table__.delete().where(OutageNode.__table__.c.outage_id == outage_id)
        )
        for nid in data.get('node_ids') or []:
            db.add(OutageNode(outage_id=outage_id, node_id=nid))
        changed.append('node_ids')

    db.commit()
    db.refresh(obj)

    write_audit(
        db,
        actor_user_id=str(user.user_id),
        action='update',
        entity='noc.outage',
        entity_id=str(obj.outage_id),
        details={'changed': changed},
    )
    db.commit()

    return obj


@router.get('/outages', response_model=OutageListOut)
def list_outages(
    status: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator', 'engineer')),
) -> OutageListOut:
    stmt = select(Outage)
    if status:
        stmt = stmt.where(Outage.status == status)
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    items = (
        db.execute(stmt.order_by(Outage.started_at.desc()).limit(limit).offset(offset))
        .scalars()
        .all()
    )
    return OutageListOut(items=items, total=total, limit=limit, offset=offset)


@router.get('/outages/{outage_id}', response_model=OutageOut)
def get_outage(
    outage_id: UUID,
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator', 'engineer')),
) -> OutageOut:
    obj = db.get(Outage, outage_id)
    if not obj:
        raise HTTPException(status_code=404, detail='Outage not found')
    return obj
