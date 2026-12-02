"""Stripe billing operations.

Two flows the backend handles:
1. Create Checkout sessions (user → upgrade) and Customer Portal sessions
   (user → manage existing subscription).
2. Receive Stripe webhooks and mirror subscription state into `profiles`.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import stripe

from app.config import get_settings

log = logging.getLogger(__name__)


def _init() -> None:
    s = get_settings()
    if not s.stripe_secret_key:
        raise RuntimeError("STRIPE_SECRET_KEY is not set.")
    stripe.api_key = s.stripe_secret_key


def create_checkout_session(*, user_id: str, email: str, plan: str) -> str:
    """Start a Stripe Checkout session for a Monthly or Annual subscription."""
    _init()
    s = get_settings()
    price = s.stripe_price_monthly if plan == "monthly" else s.stripe_price_annual
    if not price:
        raise RuntimeError(f"No Stripe price configured for plan {plan!r}.")

    session = stripe.checkout.Session.create(
        mode="subscription",
        line_items=[{"price": price, "quantity": 1}],
        success_url=s.stripe_success_url or "https://example.com/success",
        cancel_url=s.stripe_cancel_url or "https://example.com/cancel",
        customer_email=email,
        client_reference_id=user_id,
        metadata={"user_id": user_id, "plan": plan},
        subscription_data={"metadata": {"user_id": user_id, "plan": plan}},
        allow_promotion_codes=True,
    )
    return session.url


def create_portal_session(stripe_customer_id: str) -> str:
    _init()
    s = get_settings()
    session = stripe.billing_portal.Session.create(
        customer=stripe_customer_id,
        return_url=s.stripe_portal_return_url or "https://example.com/account",
    )
    return session.url


def construct_event(payload: bytes, signature: str) -> stripe.Event:
    s = get_settings()
    if not s.stripe_webhook_secret:
        raise RuntimeError("STRIPE_WEBHOOK_SECRET is not set.")
    return stripe.Webhook.construct_event(
        payload=payload,
        sig_header=signature,
        secret=s.stripe_webhook_secret,
    )


def plan_from_price_id(price_id: str | None) -> tuple[str, int]:
    """Map a Stripe price ID to (plan_name, plan_cap)."""
    s = get_settings()
    if price_id == s.stripe_price_monthly:
        return "monthly", s.plan_cap_programs_per_month
    if price_id == s.stripe_price_annual:
        return "annual", s.plan_cap_programs_per_month
    return "free", s.free_cap_programs_per_month


def ts_to_dt(unix_ts: int | None) -> datetime | None:
    if unix_ts is None:
        return None
    return datetime.fromtimestamp(unix_ts, tz=timezone.utc)


def subscription_to_profile_patch(sub: Any) -> dict[str, Any]:
    """Convert a Stripe subscription object into a `profiles` update dict."""
    price_id = None
    items = sub.get("items", {}).get("data", [])
    if items:
        price_id = items[0].get("price", {}).get("id")
    plan, cap = plan_from_price_id(price_id)

    return {
        "plan": plan if sub.get("status") in {"active", "trialing"} else "free",
        "plan_cap": cap,
        "period_start": ts_to_dt(sub.get("current_period_start")).isoformat() if sub.get("current_period_start") else None,
        "period_end": ts_to_dt(sub.get("current_period_end")).isoformat() if sub.get("current_period_end") else None,
    }
