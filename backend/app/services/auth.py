"""Supabase JWT verification used as a FastAPI dependency.

The Lovable frontend obtains a Supabase session JWT via supabase-js and sends
it as `Authorization: Bearer <jwt>` on every API call. We verify the JWT
locally with the project's HS256 secret (avoid extra latency vs. calling
Supabase's auth REST API per request).

If `SUPABASE_JWT_SECRET` is unset (local CLI/dev), the dependency falls back
to reading `X-User-Id` from headers and logs a warning. Production deploys
MUST set the secret.
"""

from __future__ import annotations

import logging

import jwt
from fastapi import Header, HTTPException

from app.config import get_settings

log = logging.getLogger(__name__)


async def current_user_id(
    authorization: str | None = Header(default=None),
    x_user_id: str | None = Header(default=None),
) -> str:
    settings = get_settings()

    if not settings.supabase_jwt_secret:
        if x_user_id:
            log.warning("SUPABASE_JWT_SECRET unset — trusting X-User-Id header (DEV ONLY).")
            return x_user_id
        raise HTTPException(status_code=401, detail="Auth not configured.")

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token.")

    token = authorization.removeprefix("Bearer ").strip()
    try:
        decoded = jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            audience="authenticated",
        )
    except jwt.PyJWTError as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {e}") from e

    sub = decoded.get("sub")
    if not sub:
        raise HTTPException(status_code=401, detail="Token has no subject.")
    return sub
