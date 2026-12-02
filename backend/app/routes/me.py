"""GET /me — return the current user's profile + usage stats for the dashboard."""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.services import supabase_client
from app.services.auth import current_user_id

log = logging.getLogger(__name__)
router = APIRouter()


class MeResponse(BaseModel):
    user_id: str
    email: str
    plan: str
    plan_cap: int
    usage_this_period: int
    period_start: str | None
    period_end: str | None
    stripe_customer_id: str | None


@router.get("/me", response_model=MeResponse)
async def me(user_id: str = Depends(current_user_id)) -> MeResponse:
    profile = await asyncio.to_thread(supabase_client.get_profile, user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found.")
    usage = await asyncio.to_thread(_count_usage_in_period, user_id, profile)
    return MeResponse(
        user_id=user_id,
        email=profile["email"],
        plan=profile["plan"],
        plan_cap=profile["plan_cap"],
        usage_this_period=usage,
        period_start=profile.get("period_start"),
        period_end=profile.get("period_end"),
        stripe_customer_id=profile.get("stripe_customer_id"),
    )


def _count_usage_in_period(user_id: str, profile: dict) -> int:
    from app.services.supabase_client import _client

    client = _client()
    period_start = profile["period_start"]
    period_end = profile["period_end"]
    res = (
        client.table("usage_events")
        .select("id", count="exact")
        .eq("user_id", user_id)
        .eq("kind", "highlight")
        .gte("created_at", period_start)
        .lt("created_at", period_end)
        .execute()
    )
    return res.count or 0
