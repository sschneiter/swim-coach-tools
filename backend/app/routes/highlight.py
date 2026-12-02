"""POST /highlight — re-apply colored highlights using a saved extraction."""

from __future__ import annotations

import asyncio
import logging
import tempfile
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException

from app.models import ExtractionResult, HighlightRequest, HighlightResult
from app.services import supabase_client
from app.services.auth import current_user_id
from app.services.pdf_highlight import highlight_pdf

log = logging.getLogger(__name__)
router = APIRouter()


@router.post("/highlight", response_model=HighlightResult)
async def highlight(
    req: HighlightRequest,
    user_id: str = Depends(current_user_id),
) -> HighlightResult:
    program_row = await asyncio.to_thread(supabase_client.load_extraction, req.program_id)
    if not program_row:
        raise HTTPException(status_code=404, detail="Program not found.")
    if program_row.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Program does not belong to user.")

    extraction_dict = program_row.get("extraction_json")
    if not extraction_dict:
        raise HTTPException(
            status_code=409,
            detail="Program has no extraction yet — call /extract first.",
        )
    extraction = ExtractionResult.model_validate(extraction_dict)

    original = await asyncio.to_thread(
        supabase_client.download_original, program_row["original_pdf_path"]
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        in_path = Path(tmpdir) / "in.pdf"
        out_path = Path(tmpdir) / "out.pdf"
        in_path.write_bytes(original)

        count = await asyncio.to_thread(
            highlight_pdf, in_path, out_path, extraction, req.selections
        )
        highlighted_bytes = out_path.read_bytes()

    # Cap enforcement BEFORE handing the user a URL — fail closed on overage.
    await asyncio.to_thread(
        supabase_client.record_usage_or_402, user_id, req.program_id
    )

    storage_path = f"{user_id}/{req.program_id}-{uuid.uuid4().hex[:8]}.pdf"
    signed_url = await asyncio.to_thread(
        supabase_client.upload_highlighted, storage_path, highlighted_bytes
    )

    return HighlightResult(highlighted_pdf_url=signed_url, annotation_count=count)
