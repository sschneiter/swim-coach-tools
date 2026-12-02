"""Local-test routes — no auth, no Supabase, no Stripe.

These exist so Steve can run the whole pipeline end-to-end on his laptop.

The highlight pipeline is exposed as a 3-endpoint job:

  POST   /local/highlight/start          → {job_id}
  GET    /local/highlight/events/{id}    → Server-Sent Events
  GET    /local/highlight/result/{id}    → application/pdf

The job runs in the background; the SSE stream emits phase boundaries
("planning", "drawing", "verifying") plus periodic "still working" pings
so the UI can show the user what's happening instead of spinning blank.

Sessions live in a stable tmpdir so they survive `uvicorn --reload`.
"""

from __future__ import annotations

import asyncio
import json
import logging
import tempfile
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, StreamingResponse

from app.models import ExtractionResult, Selection
from app.services.llm_extract import extract_from_pages
from app.services.llm_highlight import plan_highlights
from app.services.llm_verify import verify_highlights
from app.services.pdf_extract import extract_pages
from app.services.pdf_highlight import apply_highlight_plan

log = logging.getLogger(__name__)
router = APIRouter(prefix="/local", tags=["local"])


# ---------------------------------------------------------------------------
# Session storage (survives uvicorn --reload via disk-backed sidecar files).
# ---------------------------------------------------------------------------


@dataclass
class _Session:
    pdf_path: Path
    extraction: ExtractionResult


_SESSION_DIR = Path(tempfile.gettempdir()) / "smpr_local_sessions"
_SESSION_DIR.mkdir(parents=True, exist_ok=True)
_SESSIONS: dict[str, _Session] = {}
log.info("Local-mode session dir: %s", _SESSION_DIR)


def _load_session(session_id: str) -> _Session | None:
    if session_id in _SESSIONS:
        return _SESSIONS[session_id]
    pdf_path = _SESSION_DIR / f"{session_id}.pdf"
    json_path = _SESSION_DIR / f"{session_id}.json"
    if not pdf_path.exists() or not json_path.exists():
        return None
    extraction = ExtractionResult.model_validate_json(json_path.read_text())
    sess = _Session(pdf_path=pdf_path, extraction=extraction)
    _SESSIONS[session_id] = sess
    return sess


# ---------------------------------------------------------------------------
# Highlight job state.
# ---------------------------------------------------------------------------


@dataclass
class _Job:
    queue: asyncio.Queue[dict[str, Any]] = field(default_factory=asyncio.Queue)
    result_path: Path | None = None
    report: dict[str, Any] | None = None
    error: str | None = None
    done: bool = False
    started_at: float = field(default_factory=time.time)


_JOBS: dict[str, _Job] = {}


async def _emit(job: _Job, event: dict[str, Any]) -> None:
    await job.queue.put(event)


# ---------------------------------------------------------------------------
# Extract — synchronous; this one is fast enough that the UI shows a single
# spinner. The slow step is the highlight pipeline below.
# ---------------------------------------------------------------------------


@router.post("/extract")
async def local_extract(pdf: UploadFile = File(...)) -> dict:
    """Blocking extraction endpoint — kept for CLI-style testing.

    The browser frontend uses /extract/start + /extract/events for streaming
    progress and Claude's thinking. This endpoint just waits for the result.
    """
    if pdf.content_type not in {"application/pdf", "application/x-pdf"}:
        raise HTTPException(status_code=400, detail=f"Expected a PDF, got {pdf.content_type!r}.")
    body = await pdf.read()
    if len(body) > 50 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF too large (>50MB).")

    session_id = uuid.uuid4().hex
    pdf_path = _SESSION_DIR / f"{session_id}.pdf"
    pdf_path.write_bytes(body)

    pages = await asyncio.to_thread(extract_pages, pdf_path)
    if not pages:
        raise HTTPException(status_code=400, detail="PDF has no pages.")
    extraction = await extract_from_pages(pages)

    (_SESSION_DIR / f"{session_id}.json").write_text(extraction.model_dump_json())
    _SESSIONS[session_id] = _Session(pdf_path=pdf_path, extraction=extraction)
    return {
        "session_id": session_id,
        "page_count": len(pages),
        "extraction": extraction.model_dump(),
    }


# ---------------------------------------------------------------------------
# Extract as a streaming job (mirror of the highlight job pattern).
# ---------------------------------------------------------------------------


@router.post("/extract/start")
async def extract_start(pdf: UploadFile = File(...)) -> dict[str, str]:
    if pdf.content_type not in {"application/pdf", "application/x-pdf"}:
        raise HTTPException(status_code=400, detail=f"Expected a PDF, got {pdf.content_type!r}.")
    body = await pdf.read()
    if len(body) > 50 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF too large (>50MB).")

    session_id = uuid.uuid4().hex
    pdf_path = _SESSION_DIR / f"{session_id}.pdf"
    pdf_path.write_bytes(body)

    job_id = uuid.uuid4().hex
    job = _Job()
    _JOBS[job_id] = job
    asyncio.create_task(_run_extract_job(job_id, job, session_id, pdf_path))
    return {"job_id": job_id, "session_id": session_id}


@router.get("/extract/events/{job_id}")
async def extract_events(job_id: str, request: Request) -> StreamingResponse:
    # Same shape as highlight_events — share the implementation.
    return await highlight_events(job_id, request)


async def _run_extract_job(
    job_id: str,
    job: _Job,
    session_id: str,
    pdf_path: Path,
) -> None:
    try:
        await _emit(job, {
            "kind": "phase_start",
            "phase": "reading",
            "message": "Reading PDF text with PyMuPDF…",
        })
        pages = await asyncio.to_thread(extract_pages, pdf_path)
        if not pages:
            await _emit(job, {"kind": "error", "message": "PDF has no pages."})
            return
        await _emit(job, {
            "kind": "phase_end",
            "phase": "reading",
            "message": f"Read {len(pages)} page(s).",
        })

        await _emit(job, {
            "kind": "phase_start",
            "phase": "identifying",
            "message": "Claude Opus 4.7 is identifying every swimmer and team…",
        })

        async def on_extract_thinking(chunk: str) -> None:
            await _emit(job, {
                "kind": "claude_thinking",
                "phase": "identifying",
                "chunk": chunk,
            })

        extract_task = asyncio.create_task(
            extract_from_pages(pages, on_thinking=on_extract_thinking)
        )
        await _ping_until_done(job, extract_task, "identifying", "Claude is reading the program…")
        extraction = await extract_task

        (_SESSION_DIR / f"{session_id}.json").write_text(extraction.model_dump_json())
        _SESSIONS[session_id] = _Session(pdf_path=pdf_path, extraction=extraction)

        await _emit(job, {
            "kind": "phase_end",
            "phase": "identifying",
            "message": (
                f"Found {len(extraction.swimmers)} swimmer(s) across "
                f"{len(extraction.teams)} team(s)."
            ),
        })

        await _emit(job, {
            "kind": "done",
            "message": "Ready to pick highlights.",
            "session_id": session_id,
            "page_count": len(pages),
            "extraction": extraction.model_dump(),
            "elapsed_seconds": round(time.time() - job.started_at, 1),
        })
        job.done = True
    except Exception as e:
        log.exception("Extract job %s failed", job_id)
        job.error = str(e)
        await _emit(job, {"kind": "error", "message": str(e)})


# ---------------------------------------------------------------------------
# Highlight pipeline as a backgrounded job + SSE stream.
# ---------------------------------------------------------------------------


@router.post("/highlight/start")
async def highlight_start(
    session_id: str = Form(...),
    selections_json: str = Form(...),
) -> dict[str, str]:
    sess = _load_session(session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Unknown session_id — re-upload the PDF.")

    try:
        raw = json.loads(selections_json)
        selections = [Selection.model_validate(s) for s in raw]
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Bad selections_json: {e}") from e

    job_id = uuid.uuid4().hex
    job = _Job()
    _JOBS[job_id] = job
    asyncio.create_task(_run_highlight_job(job_id, job, sess, selections))
    return {"job_id": job_id}


@router.get("/highlight/events/{job_id}")
async def highlight_events(job_id: str, request: Request) -> StreamingResponse:
    job = _JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Unknown job_id.")

    async def gen():
        while True:
            if await request.is_disconnected():
                return
            try:
                event = await asyncio.wait_for(job.queue.get(), timeout=20.0)
            except asyncio.TimeoutError:
                # Idle keep-alive — keeps proxies from closing the connection.
                yield ": keepalive\n\n"
                continue
            yield f"data: {json.dumps(event)}\n\n"
            if event.get("kind") in {"done", "error"}:
                return

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # nginx hint; harmless if not behind nginx
        },
    )


@router.get("/highlight/result/{job_id}")
async def highlight_result(job_id: str) -> FileResponse:
    job = _JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Unknown job_id.")
    if not job.done or not job.result_path or not job.result_path.exists():
        raise HTTPException(status_code=409, detail="Job not finished yet.")
    return FileResponse(
        job.result_path,
        media_type="application/pdf",
        filename="highlighted.pdf",
        headers={"X-Verification": json.dumps(job.report or {}, ensure_ascii=True)},
    )


async def _run_highlight_job(
    job_id: str,
    job: _Job,
    sess: _Session,
    selections: list[Selection],
) -> None:
    try:
        await _emit(job, {
            "kind": "phase_start",
            "phase": "reading",
            "message": "Re-reading the PDF text…",
        })
        pages = await asyncio.to_thread(extract_pages, sess.pdf_path)
        await _emit(job, {
            "kind": "phase_end",
            "phase": "reading",
            "message": f"Read {len(pages)} pages of text.",
        })

        # ----------------- Plan -----------------
        await _emit(job, {
            "kind": "phase_start",
            "phase": "planning",
            "message": "Claude Opus 4.7 is reasoning about which lines to highlight…",
        })

        async def on_plan_thinking(chunk: str) -> None:
            await _emit(job, {
                "kind": "claude_thinking",
                "phase": "planning",
                "chunk": chunk,
            })

        plan_task = asyncio.create_task(
            plan_highlights(pages, sess.extraction, selections, on_thinking=on_plan_thinking)
        )
        await _ping_until_done(job, plan_task, "planning", "Claude is thinking…")
        plan_result = await plan_task
        if not plan_result.items:
            await _emit(job, {
                "kind": "error",
                "message": "Planner returned no highlights — nothing matched your selections.",
            })
            job.error = "empty plan"
            return
        await _emit(job, {
            "kind": "phase_end",
            "phase": "planning",
            "message": f"Plan: {len(plan_result.items)} line(s) to highlight.",
            "detail": plan_result.notes or "",
        })

        # ----------------- Draw -----------------
        await _emit(job, {
            "kind": "phase_start",
            "phase": "drawing",
            "message": "Drawing full-row highlights on the PDF…",
        })
        out_path = _SESSION_DIR / f"{job_id}-highlighted.pdf"
        applied = await asyncio.to_thread(
            apply_highlight_plan, sess.pdf_path, out_path, plan_result.items
        )
        applied_count = sum(1 for a in applied if a.applied)
        missed = [a for a in applied if not a.applied]
        await _emit(job, {
            "kind": "phase_end",
            "phase": "drawing",
            "message": (
                f"Drew {applied_count}/{len(plan_result.items)} highlight(s)"
                + (f"  ·  {len(missed)} couldn't be located on the page" if missed else "")
            ),
        })

        # ----------------- Verify -----------------
        verification = None
        try:
            await _emit(job, {
                "kind": "phase_start",
                "phase": "verifying",
                "message": "Asking Claude to double-check the highlights…",
            })

            async def on_verify_thinking(chunk: str) -> None:
                await _emit(job, {
                    "kind": "claude_thinking",
                    "phase": "verifying",
                    "chunk": chunk,
                })

            verify_task = asyncio.create_task(
                verify_highlights(
                    pages, sess.extraction, selections, applied,
                    on_thinking=on_verify_thinking,
                )
            )
            await _ping_until_done(job, verify_task, "verifying", "Claude is reviewing the result…")
            verification = await verify_task
            await _emit(job, {
                "kind": "phase_end",
                "phase": "verifying",
                "message": (
                    f"{len(verification.issues)} issue(s) flagged"
                    if verification.issues
                    else "No issues flagged."
                ),
                "detail": verification.summary,
            })
        except Exception as e:
            log.warning("Verification failed: %s", e)
            await _emit(job, {
                "kind": "phase_end",
                "phase": "verifying",
                "message": f"Verification skipped ({e}).",
            })

        # ----------------- Wrap up -----------------
        report = {
            "plan_count": len(plan_result.items),
            "applied_count": applied_count,
            "missed": [
                {"page": a.page, "needle": a.line_text, "reason": a.reason}
                for a in missed
            ],
            "plan_notes": plan_result.notes,
            "verification": (
                {
                    "summary": verification.summary,
                    "issues": [asdict(i) for i in verification.issues],
                }
                if verification
                else None
            ),
        }
        job.result_path = out_path
        job.report = report
        job.done = True
        await _emit(job, {
            "kind": "done",
            "message": "Highlighted PDF is ready.",
            "result_url": f"/local/highlight/result/{job_id}",
            "annotation_count": applied_count,
            "report": report,
            "elapsed_seconds": round(time.time() - job.started_at, 1),
        })
    except Exception as e:
        log.exception("Highlight job %s failed", job_id)
        job.error = str(e)
        await _emit(job, {"kind": "error", "message": str(e)})


async def _ping_until_done(
    job: _Job,
    task: asyncio.Task,
    phase: str,
    message: str,
    interval: float = 4.0,
) -> None:
    """While `task` is running, emit a ping every `interval` seconds.

    This is what gives the UI a heartbeat during long Claude calls — without
    it, the user stares at a single status message and assumes it's frozen.
    """
    started = time.time()
    while not task.done():
        try:
            await asyncio.wait_for(asyncio.shield(task), timeout=interval)
            return
        except asyncio.TimeoutError:
            elapsed = int(time.time() - started)
            await _emit(job, {
                "kind": "ping",
                "phase": phase,
                "message": f"{message} ({elapsed}s elapsed)",
                "elapsed": elapsed,
            })
