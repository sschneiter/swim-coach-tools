"""POST /extract — download a PDF, run the PyMuPDF+Claude pipeline, persist."""

from __future__ import annotations

import asyncio
import logging
import tempfile
from pathlib import Path

import httpx
from fastapi import APIRouter, Depends, HTTPException

from app.models import ExtractionResult, ExtractRequest
from app.services import supabase_client
from app.services.auth import current_user_id
from app.services.llm_extract import extract_from_pages
from app.services.pdf_extract import extract_pages

log = logging.getLogger(__name__)
router = APIRouter()


@router.post("/extract", response_model=ExtractionResult)
async def extract(
    req: ExtractRequest,
    user_id: str = Depends(current_user_id),
) -> ExtractionResult:
    # Confirm the program belongs to this user before doing any expensive work.
    try:
        row = await asyncio.to_thread(supabase_client.load_extraction, req.program_id)
        if row and row.get("user_id") != user_id:
            raise HTTPException(status_code=403, detail="Program does not belong to user.")
    except RuntimeError:
        # Supabase not configured (CLI/dev) — skip ownership check.
        pass

    pdf_bytes = await _download(req.pdf_url)
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=True) as tmp:
        tmp.write(pdf_bytes)
        tmp.flush()

        pages = await asyncio.to_thread(extract_pages, Path(tmp.name))
        if not pages:
            raise HTTPException(status_code=400, detail="PDF has no pages.")

        result = await extract_from_pages(pages)

    try:
        await asyncio.to_thread(
            supabase_client.save_extraction, req.program_id, result.model_dump()
        )
    except RuntimeError as e:
        # Supabase not configured — fine for local/dev usage, just log it.
        log.warning("Skipping save_extraction: %s", e)

    return result


async def _download(url: str) -> bytes:
    async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as c:
        r = await c.get(url)
        r.raise_for_status()
        return r.content
