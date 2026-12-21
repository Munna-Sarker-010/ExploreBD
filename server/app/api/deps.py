from __future__ import annotations

from typing import Any

from fastapi import Depends, Request, HTTPException, status

from ..services.auth_service import jwt_auth


async def get_current_user(request: Request) -> dict[str, Any]:
    # Prefer the explicit Authorization Bearer token over a possibly stale cookie.
    candidates: list[str] = []
    authorization = request.headers.get("Authorization")
    if authorization and authorization.startswith("Bearer "):
        bearer = authorization.split(" ", 1)[1].strip()
        if bearer:
            candidates.append(bearer)

    cookie_token = request.cookies.get("accessToken")
    if cookie_token and cookie_token not in candidates:
        candidates.append(cookie_token)

    if not candidates:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing auth token")

    for token in candidates:
        try:
            return jwt_auth.verify_token(token)
        except Exception:
            continue

    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid auth token")

