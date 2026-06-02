from __future__ import annotations

from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.db.deps import get_db
from app.models.auth import UserAccount
from app.services.auth_service import get_user_roles

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Security(bearer),
    db: Session = Depends(get_db),
) -> tuple[UserAccount, list[str]]:
    if creds is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        payload = decode_token(creds.credentials)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

    if payload.get('typ') != 'access':
        raise HTTPException(status_code=401, detail="Invalid token type")

    user_id = payload.get('sub')
    user = db.get(UserAccount, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User inactive")

    # Propagate actor into PostgreSQL session for DB-level triggers (optional).
    # backend sets current_setting("app.user_id") so triggers can attribute changes.
    db.execute(text("SELECT set_config('app.user_id', :uid, true)"), {"uid": str(user.user_id)})

    roles = payload.get('roles') or get_user_roles(db, user.user_id)
    return user, list(roles)


def require_roles(*allowed: str):
    def _dep(user_roles=Depends(get_current_user)):
        _, roles = user_roles
        if not set(roles).intersection(set(allowed)):
            raise HTTPException(status_code=403, detail="Forbidden")
        return user_roles

    return _dep
