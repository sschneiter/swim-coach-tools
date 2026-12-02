"""Billing routes — start Checkout, open Customer Portal, receive webhooks.

The Lovable frontend calls /billing/checkout and /billing/portal with the
user's Supabase JWT (verified by `current_user_id`). Stripe calls
/stripe/webhook directly; we verify its signature.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel

from app.services import stripe_client, supabase_client
from app.services.auth import current_user_id

log = logging.getLogger(__name__)
router = APIRouter()


class CheckoutRequest(BaseModel):
    plan: Literal["monthly", "annual"]


class UrlResponse(BaseModel):
    url: str


@router.post("/billing/checkout", response_model=UrlResponse)
async def checkout(
    body: CheckoutRequest,
    user_id: str = Depends(current_user_id),
) -> UrlResponse:
    profile = await asyncio.to_thread(supabase_client.get_profile, user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found.")
    url = await asyncio.to_thread(
        stripe_client.create_checkout_session,
        user_id=user_id,
        email=profile["email"],
        plan=body.plan,
    )
    return UrlResponse(url=url)


@router.post("/billing/portal", response_model=UrlResponse)
async def portal(user_id: str = Depends(current_user_id)) -> UrlResponse:
    profile = await asyncio.to_thread(supabase_client.get_profile, user_id)
    if not profile or not profile.get("stripe_customer_id"):
        raise HTTPException(
            status_code=409,
            detail="No Stripe customer for this user yet — start a subscription first.",
        )
    url = await asyncio.to_thread(
        stripe_client.create_portal_session, profile["stripe_customer_id"]
    )
    return UrlResponse(url=url)


@router.post("/stripe/webhook")
async def stripe_webhook(
    request: Request,
    stripe_signature: str | None = Header(default=None, alias="stripe-signature"),
) -> dict[str, str]:
    if not stripe_signature:
        raise HTTPException(status_code=400, detail="Missing Stripe-Signature header.")
    body = await request.body()

    try:
        event = await asyncio.to_thread(stripe_client.construct_event, body, stripe_signature)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Webhook signature failure: {e}") from e

    event_id = event["id"]
    event_type = event["type"]
    obj = event["data"]["object"]
    log.info("Stripe webhook received: %s (%s)", event_type, event_id)

    user_id = _user_id_from_event(event_type, obj)
    inserted = await asyncio.to_thread(
        supabase_client.upsert_subscription_event,
        stripe_event_id=event_id,
        stripe_event_type=event_type,
        user_id=user_id,
        payload=event,
    )
    if not inserted:
        return {"status": "duplicate"}

    if event_type == "checkout.session.completed":
        await _handle_checkout_completed(obj)
    elif event_type in {"customer.subscription.created", "customer.subscription.updated"}:
        await _handle_subscription(obj)
    elif event_type == "customer.subscription.deleted":
        await _handle_subscription_deleted(obj)
    elif event_type == "invoice.paid":
        await _handle_invoice_paid(obj)
    else:
        log.info("Unhandled webhook type %s — acknowledged.", event_type)

    return {"status": "ok"}


def _user_id_from_event(event_type: str, obj: dict) -> str | None:
    if event_type == "checkout.session.completed":
        return obj.get("client_reference_id") or (obj.get("metadata") or {}).get("user_id")
    md = obj.get("metadata") or {}
    return md.get("user_id")


async def _handle_checkout_completed(obj: dict) -> None:
    user_id = obj.get("client_reference_id") or (obj.get("metadata") or {}).get("user_id")
    customer_id = obj.get("customer")
    if not user_id or not customer_id:
        log.warning("checkout.session.completed missing user_id/customer: %s", obj.get("id"))
        return
    await asyncio.to_thread(
        supabase_client.update_profile, user_id, {"stripe_customer_id": customer_id}
    )


async def _handle_subscription(sub: dict) -> None:
    user_id = (sub.get("metadata") or {}).get("user_id")
    if not user_id:
        user_id = await asyncio.to_thread(
            supabase_client.find_user_by_stripe_customer, sub.get("customer", "")
        )
    if not user_id:
        log.warning("subscription.* missing user_id; sub=%s", sub.get("id"))
        return
    patch = stripe_client.subscription_to_profile_patch(sub)
    await asyncio.to_thread(supabase_client.update_profile, user_id, patch)


async def _handle_subscription_deleted(sub: dict) -> None:
    user_id = (sub.get("metadata") or {}).get("user_id")
    if not user_id:
        user_id = await asyncio.to_thread(
            supabase_client.find_user_by_stripe_customer, sub.get("customer", "")
        )
    if not user_id:
        return
    from app.config import get_settings

    s = get_settings()
    await asyncio.to_thread(
        supabase_client.update_profile,
        user_id,
        {"plan": "free", "plan_cap": s.free_cap_programs_per_month},
    )


async def _handle_invoice_paid(invoice: dict) -> None:
    # Each successful invoice advances the period. The full subscription
    # object will fire a subscription.updated event right after, which
    # carries the new current_period_start/end, so we only need to *log*
    # invoice.paid here — the subscription handler does the work.
    log.info("invoice.paid for customer %s (no-op)", invoice.get("customer"))
