from __future__ import annotations

import time

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.api.deps.auth import get_current_user
from app.db.deps import get_db
from app.schemas.auth import LoginIn, MeOut, TokenOut
from app.services import auth_service

router = APIRouter()

LOGIN_RATE_LIMIT_WINDOW_SECONDS = 60
LOGIN_RATE_LIMIT_MAX_ATTEMPTS = 5
_LOGIN_ATTEMPTS: dict[str, list[float]] = {}


def _login_rate_key(request: Request, email: str) -> str:
    ip = request.client.host if request.client else "unknown"
    return f"{ip}:{email.lower()}"


def _enforce_login_rate_limit(key: str) -> None:
    now = time.monotonic()
    window_start = now - LOGIN_RATE_LIMIT_WINDOW_SECONDS
    attempts = [ts for ts in _LOGIN_ATTEMPTS.get(key, []) if ts >= window_start]
    if len(attempts) >= LOGIN_RATE_LIMIT_MAX_ATTEMPTS:
        _LOGIN_ATTEMPTS[key] = attempts
        raise HTTPException(
            status_code=429,
            detail="Too many login attempts. Try again later.",
            headers={"Retry-After": str(LOGIN_RATE_LIMIT_WINDOW_SECONDS)},
        )
    attempts.append(now)
    _LOGIN_ATTEMPTS[key] = attempts


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, request: Request, db: Session = Depends(get_db)) -> TokenOut:
    rate_key = _login_rate_key(request, payload.email)
    _enforce_login_rate_limit(rate_key)

    try:
        access, refresh = auth_service.login(
            db,
            email=payload.email,
            password=payload.password,
            user_agent=request.headers.get('user-agent'),
            ip=request.client.host if request.client else None,
        )
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid credentials") from None

    _LOGIN_ATTEMPTS.pop(rate_key, None)
    return TokenOut(access_token=access, refresh_token=refresh)


@router.post("/refresh", response_model=TokenOut)
def refresh_token(refresh_token: str, db: Session = Depends(get_db)) -> TokenOut:
    try:
        access, refresh = auth_service.refresh(db, refresh_token)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid refresh token") from None

    return TokenOut(access_token=access, refresh_token=refresh)


@router.get("/me", response_model=MeOut)
def me(user_roles=Depends(get_current_user), db: Session = Depends(get_db)) -> MeOut:
    user, roles = user_roles
    return MeOut(user_id=str(user.user_id), email=user.email, full_name=user.full_name, roles=roles)
