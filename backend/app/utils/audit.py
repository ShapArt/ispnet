from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.orm import Session


def write_audit(
    db: Session,
    *,
    actor_user_id: str | None,
    action: str,
    entity: str,
    entity_id: str | None,
    details: dict | None = None,
) -> None:
    db.execute(
        text(
            """
            INSERT INTO audit.audit_log(actor_user_id, action, entity, entity_id, details)
            VALUES (:actor_user_id, :action, :entity, :entity_id, CAST(:details AS jsonb))
            """
        ),
        {
            "actor_user_id": actor_user_id,
            "action": action,
            "entity": entity,
            "entity_id": entity_id,
            "details": None if details is None else __import__('json').dumps(details),
        },
    )
