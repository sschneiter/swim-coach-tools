"""Thin wrapper around supabase-py for storage + programs/usage tables.

This is intentionally a small surface — just the operations the routes need.
The wiring to real Supabase happens via env vars in `Settings`. In dev with
no Supabase configured, methods raise so misconfiguration is caught early.
"""

from __future__ import annotations

import logging
from typing import Any

from supabase import Client, create_client

from app.config import get_settings

log = logging.getLogger(__name__)


def _client() -> Client:
    s = get_settings()
    if not s.supabase_url or not s.supabase_service_role_key:
        raise RuntimeError(
            "Supabase is not configured. Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in .env."
        )
    return create_client(s.supabase_url, s.supabase_service_role_key)


def download_original(storage_path: str) -> bytes:
    """Download an original-PDF object from the originals bucket."""
    s = get_settings()
    client = _client()
    resp = client.storage.from_(s.supabase_originals_bucket).download(storage_path)
    if isinstance(resp, bytes):
        return resp
    raise RuntimeError(f"Unexpected download response type: {type(resp)}")


def upload_highlighted(storage_path: str, data: bytes) -> str:
    """Upload a highlighted PDF and return a signed URL valid for 24h."""
    s = get_settings()
    client = _client()
    bucket = client.storage.from_(s.supabase_highlighted_bucket)
    bucket.upload(
        path=storage_path,
        file=data,
        file_options={"content-type": "application/pdf", "upsert": "true"},
    )
    signed = bucket.create_signed_url(storage_path, expires_in=60 * 60 * 24)
    return signed["signedURL"]


def save_extraction(program_id: str, extraction_json: dict[str, Any]) -> None:
    client = _client()
    client.table("programs").update(
        {"extraction_json": extraction_json, "status": "ready"}
    ).eq("id", program_id).execute()


def load_extraction(program_id: str) -> dict[str, Any]:
    client = _client()
    res = (
        client.table("programs")
        .select("extraction_json, original_pdf_path, user_id")
        .eq("id", program_id)
        .single()
        .execute()
    )
    return res.data


def get_profile(user_id: str) -> dict[str, Any] | None:
    client = _client()
    res = client.table("profiles").select("*").eq("user_id", user_id).maybe_single().execute()
    return res.data if res else None


def update_profile(user_id: str, patch: dict[str, Any]) -> None:
    client = _client()
    # Drop None values so we don't clobber existing fields.
    clean = {k: v for k, v in patch.items() if v is not None}
    if not clean:
        return
    client.table("profiles").update(clean).eq("user_id", user_id).execute()


def upsert_subscription_event(
    *, stripe_event_id: str, stripe_event_type: str, user_id: str | None, payload: dict[str, Any]
) -> bool:
    """Insert an idempotency record. Returns True if newly inserted, False if duplicate."""
    client = _client()
    try:
        client.table("subscription_events").insert(
            {
                "stripe_event_id": stripe_event_id,
                "stripe_event_type": stripe_event_type,
                "user_id": user_id,
                "payload": payload,
            }
        ).execute()
        return True
    except Exception as e:  # supabase-py raises on unique violation
        log.info("Webhook event %s already processed: %s", stripe_event_id, e)
        return False


def find_user_by_stripe_customer(stripe_customer_id: str) -> str | None:
    client = _client()
    res = (
        client.table("profiles")
        .select("user_id")
        .eq("stripe_customer_id", stripe_customer_id)
        .maybe_single()
        .execute()
    )
    return res.data["user_id"] if res and res.data else None


def record_usage_or_402(user_id: str, program_id: str) -> None:
    """Insert a usage_events row iff the user is under their cap.

    This must be a single Postgres function for atomicity — define
    `record_highlight_usage(p_user_id uuid, p_program_id uuid)` in
    supabase/schema.sql which returns 'ok' or raises 'cap_exceeded'.
    """
    client = _client()
    res = client.rpc(
        "record_highlight_usage",
        {"p_user_id": user_id, "p_program_id": program_id},
    ).execute()
    if res.data == "cap_exceeded":
        from fastapi import HTTPException

        raise HTTPException(
            status_code=402,
            detail={
                "error": "cap_exceeded",
                "message": "You've hit your monthly program cap.",
            },
        )
