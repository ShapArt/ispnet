from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps.auth import require_roles
from app.db.deps import get_db

router = APIRouter()


@router.get('/tasks')
def provisioning_tasks(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator', 'engineer')),
):
    rows = db.execute(text("""
        SELECT pt.provisioning_task_id, pt.status, pt.created_at, pt.completed_at,
               c.contract_no, cu.full_name AS customer_name,
               pt.request_payload, pt.result_payload
        FROM noc.provisioning_task pt
        JOIN crm.contract c ON c.contract_id = pt.contract_id
        JOIN crm.customer cu ON cu.customer_id = c.customer_id
        ORDER BY pt.created_at DESC
    """)).mappings().all()
    return [dict(r) for r in rows]


@router.get('/topology')
def topology(
    db: Session = Depends(get_db),
    user_roles=Depends(require_roles('admin', 'operator', 'engineer')),
):
    nodes = db.execute(text('SELECT node_id::text AS id, name, node_type, status FROM noc.network_node ORDER BY name')).mappings().all()
    edges = db.execute(text('SELECT connection_id::text AS id, from_node, from_port, to_node, to_port, link_type, status FROM noc.v_topology_edges')).mappings().all()
    capacity = db.execute(text('SELECT * FROM noc.v_node_capacity ORDER BY name')).mappings().all()
    return {'nodes': [dict(r) for r in nodes], 'edges': [dict(r) for r in edges], 'capacity': [dict(r) for r in capacity]}
