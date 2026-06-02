from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, create_refresh_token, decode_token, verify_password
from app.models.auth import LoginAttempt, RefreshToken, Role, UserAccount, UserRole


def _hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def get_user_by_email(db: Session, email: str) -> UserAccount | None:
    return db.execute(select(UserAccount).where(UserAccount.email == email)).scalar_one_or_none()


def get_user_roles(db: Session, user_id) -> list[str]:
    rows = db.execute(
        select(Role.code)
        .join(UserRole, UserRole.role_id == Role.role_id)
        .where(UserRole.user_id == user_id)
    ).all()
    return [r[0] for r in rows]


def _record_login_attempt(db: Session, email: str, success: bool, ip: str | None, user_agent: str | None, reason: str | None = None) -> None:
    db.add(LoginAttempt(email=email, success=success, ip=ip, user_agent=user_agent, reason=reason))
    db.commit()


def login(db: Session, email: str, password: str, user_agent: str | None, ip: str | None) -> tuple[str, str]:
    user = get_user_by_email(db, email)
    if not user or not user.is_active:
        _record_login_attempt(db, email, False, ip, user_agent, 'user_not_found_or_inactive')
        raise ValueError('invalid_credentials')
    # NOTE: seed uses pgcrypto crypt(), which produces bcrypt-compatible hashes.
    if not verify_password(password, user.password_hash):
        _record_login_attempt(db, email, False, ip, user_agent, 'bad_password')
        raise ValueError('invalid_credentials')

    _record_login_attempt(db, email, True, ip, user_agent, None)
    roles = get_user_roles(db, user.user_id)
    access = create_access_token(subject=str(user.user_id), roles=roles)
    refresh, exp = create_refresh_token(subject=str(user.user_id))

    db.add(
        RefreshToken(
            user_id=user.user_id,
            token_hash=_hash_refresh_token(refresh),
            expires_at=exp,
            user_agent=user_agent,
            ip=ip,
        )
    )
    db.commit()

    return access, refresh


def refresh(db: Session, refresh_token: str) -> tuple[str, str]:
    payload = decode_token(refresh_token)
    if payload.get('typ') != 'refresh':
        raise ValueError('invalid_token')

    token_hash = _hash_refresh_token(refresh_token)
    rt = db.execute(
        select(RefreshToken)
        .where(RefreshToken.token_hash == token_hash)
        .where(RefreshToken.revoked_at.is_(None))
    ).scalar_one_or_none()
    if not rt:
        raise ValueError('invalid_token')

    if rt.expires_at.replace(tzinfo=timezone.utc) <= datetime.now(timezone.utc):
        raise ValueError('expired')

    user = db.get(UserAccount, rt.user_id)
    if not user or not user.is_active:
        raise ValueError('invalid_token')

    # Rotate refresh token
    rt.revoked_at = datetime.now(timezone.utc)

    roles = get_user_roles(db, user.user_id)
    access = create_access_token(subject=str(user.user_id), roles=roles)
    new_refresh, exp = create_refresh_token(subject=str(user.user_id))

    db.add(
        RefreshToken(
            user_id=user.user_id,
            token_hash=_hash_refresh_token(new_refresh),
            expires_at=exp,
        )
    )
    db.commit()

    return access, new_refresh
