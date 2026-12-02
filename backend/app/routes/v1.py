"""v1 local routes: smart find, then highlight. No AI, no auth.

  POST /v1/upload      multipart pdf      -> {session_id, pages, scanned_pages, swimmers, teams}
  POST /v1/convert     multipart files    -> same as upload, plus {converted: {...}}
                       (photos or a scanned PDF, rebuilt as a clean PDF via Cloud Vision)
  POST /v1/convert/start  multipart files -> {job_id}; the same work in the background
  GET  /v1/convert/job/{id}               -> {stage, done, total, percent, result | error}
  POST /v1/convert/{id}/header  JSON      -> redraws the clean PDF with an edited header
  GET  /v1/clean/{id}                     -> the clean (unhighlighted) PDF
  POST /v1/highlight   JSON selections    -> {result_url, summary}
  GET  /v1/result/{id}                    -> application/pdf

Sessions live in a temp dir so they survive `uvicorn --reload`.
"""

from __future__ import annotations

import asyncio
import json
import re
import tempfile
import time
import uuid
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from app.services.finder import Query, find, suggest_index
from app.services.program_ocr import convert as program_ocr
from app.services.program_ocr.vision import VisionNotConfigured
from app.services.layout import PageLayout, analyze_pdf
from app.services.painter import Paint, paint_pdf, verify_unchanged

router = APIRouter(prefix="/v1", tags=["v1"])

_DIR = Path(tempfile.gettempdir()) / "smpr_v1_sessions"
_DIR.mkdir(parents=True, exist_ok=True)
_LAYOUTS: dict[str, list[PageLayout]] = {}
_MAX_BYTES = 40 * 1024 * 1024
_KEEP_SECONDS = 60 * 60  # uploads and results are deleted after an hour


def _purge_old() -> None:
    cutoff = time.time() - _KEEP_SECONDS
    for f in [*_DIR.glob("*.pdf"), *_DIR.glob("*.convert.json"), *_DIR.glob("*.page*.jpg")]:
        try:
            if f.stat().st_mtime < cutoff:
                f.unlink()
                _LAYOUTS.pop(f.stem, None)
        except OSError:
            pass


def _layouts(session_id: str) -> list[PageLayout]:
    if session_id not in _LAYOUTS:
        pdf = _DIR / f"{session_id}.pdf"
        if not pdf.exists():
            raise HTTPException(404, "Upload expired — please upload the program again.")
        _LAYOUTS[session_id] = analyze_pdf(pdf)
    return _LAYOUTS[session_id]


@router.post("/upload")
async def upload(pdf: UploadFile = File(...)) -> dict:
    _purge_old()
    body = await pdf.read()
    if len(body) > _MAX_BYTES:
        raise HTTPException(413, "That PDF is over 40 MB.")
    if not body.startswith(b"%PDF"):
        raise HTTPException(400, "That file isn't a PDF.")
    sid = uuid.uuid4().hex
    path = _DIR / f"{sid}.pdf"
    path.write_bytes(body)
    t0 = time.perf_counter()
    try:
        pages = await asyncio.to_thread(analyze_pdf, path)
    except Exception as e:  # corrupt / encrypted PDFs
        raise HTTPException(400, f"Couldn't read that PDF: {e}") from e
    _LAYOUTS[sid] = pages
    payload = _session_payload(sid, pages, t0)
    payload["meet_title"] = _guess_meet_title(path)
    return payload


def _guess_meet_title(path: Path) -> str:
    """The meet name from page 1, for usage stats (which meets people bring)."""
    try:
        import pymupdf

        with pymupdf.open(path) as doc:
            lines = [ln.strip() for ln in doc[0].get_text().splitlines()[:12] if ln.strip()]
        for ln in lines:
            if re.search(r"20\d\d", ln) and "MANAGER" not in ln.upper() and len(ln) > 8:
                return ln[:160]
        return lines[1][:160] if len(lines) > 1 else ""
    except Exception:
        return ""


def _session_payload(sid: str, pages: list[PageLayout], t0: float) -> dict:
    people, teams = suggest_index(pages)
    scanned = [p.page + 1 for p in pages if p.is_scan]
    return {
        "session_id": sid,
        "pages": len(pages),
        "scanned_pages": scanned,
        "all_scanned": bool(pages) and len(scanned) == len(pages),
        "swimmers": [
            {"name": s.name, "team": s.team, "age": s.age, "count": s.count} for s in people
        ],
        "teams": [{"name": t, "count": n} for t, n in teams],
        "seconds": round(time.perf_counter() - t0, 2),
    }


_MAX_FILES = 40
_IMAGE_TYPES = ("image/", "application/pdf", "application/octet-stream")


async def _read_uploads(files: list[UploadFile]) -> list[tuple[str, bytes]]:
    if not files or len(files) > _MAX_FILES:
        raise HTTPException(400, f"Choose between 1 and {_MAX_FILES} photos.")
    uploads, total = [], 0
    for f in files:
        body = await f.read()
        total += len(body)
        if total > _MAX_BYTES:
            raise HTTPException(413, "Those files add up to more than 40 MB.")
        if not (f.content_type or "").startswith(_IMAGE_TYPES):
            raise HTTPException(400, f"{f.filename} isn't a photo or PDF.")
        uploads.append((f.filename or "page", body))
    return uploads


def _convert_error(e: Exception) -> HTTPException:
    if isinstance(e, HTTPException):
        return e
    if isinstance(e, VisionNotConfigured):
        return HTTPException(503, "Reading photos isn't set up on this server yet.")
    if isinstance(e, ValueError):
        return HTTPException(400, str(e))
    return HTTPException(502, f"Couldn't read those images: {e}")


def _finish_conversion(conv: program_ocr.Conversion, t0: float, report=None) -> dict:
    """Write the clean PDF, index it for highlighting, and build the session payload."""
    report = report or (lambda *a: None)
    sid = uuid.uuid4().hex
    path = _DIR / f"{sid}.pdf"
    report("drawing", 0, 1)
    program_ocr.write_pdf(conv, str(path))
    (_DIR / f"{sid}.convert.json").write_text(json.dumps(
        {"lines": conv.lines, "header": conv.header, "checks": conv.checks}))
    # Page images, so reviewers can compare flagged lines with the original.
    for n, img in enumerate(conv.page_images, 1):
        (_DIR / f"{sid}.page{n}.jpg").write_bytes(img)
    report("indexing", 0, 1)
    pages = analyze_pdf(path)
    _LAYOUTS[sid] = pages
    payload = _session_payload(sid, pages, t0)
    payload["meet_title"] = conv.header.get("meet_title", "")
    payload["converted"] = {
        "header": conv.header,
        "checks": conv.checks,
        "check_places": conv.check_places,
        "events": conv.events,
        "entries": conv.entries,
        "pages_in": conv.pages_in,
        "clean_url": f"/v1/clean/{sid}",
    }
    return payload


@router.post("/convert")
async def convert(files: list[UploadFile] = File(...)) -> dict:
    """Photos (in page order) or a scanned PDF -> clean searchable PDF, then the usual session."""
    _purge_old()
    uploads = await _read_uploads(files)
    t0 = time.perf_counter()
    try:
        conv = await asyncio.to_thread(program_ocr.convert, uploads)
    except Exception as e:
        raise _convert_error(e) from e
    return await asyncio.to_thread(_finish_conversion, conv, t0)


# Background conversions, so the page can show real progress. Each runs in its own
# process: the parser is CPU-heavy, and in a thread it would starve the web server
# (and its health checks) on the container's small CPU share.
_JOBS: dict[str, dict] = {}
_JOB_KEEP_SECONDS = 15 * 60
# Share of the progress bar each stage covers once the upload has finished.
_STAGES = {"queued": (0, 2), "preparing": (2, 15), "reading": (15, 75),
           "rebuilding": (75, 88), "drawing": (88, 94), "indexing": (94, 99)}


def _job_file(jid: str) -> Path:
    return _DIR / f"{jid}.job.json"


def _write_job(jid: str, data: dict) -> None:
    tmp = _DIR / f"{jid}.job.tmp"
    tmp.write_text(json.dumps(data))
    tmp.replace(_job_file(jid))


def _read_job(jid: str) -> dict | None:
    try:
        return json.loads(_job_file(jid).read_text())
    except (OSError, ValueError):
        return None


def _purge_jobs() -> None:
    cutoff = time.time() - _JOB_KEEP_SECONDS
    for f in _DIR.glob("*.job.json"):
        try:
            if f.stat().st_mtime < cutoff:
                f.unlink()
                _JOBS.pop(f.name.split(".")[0], None)
        except OSError:
            pass


def _job_process(jid: str, uploads: list[tuple[str, bytes]]) -> None:
    """Runs in a child process: convert, then write the result for the parent to read."""
    state = {"stage": "queued", "done": 0, "total": 0}

    def report(stage: str, done: int = 0, total: int = 0) -> None:
        state.update(stage=stage, done=done, total=total)
        _write_job(jid, state)

    t0 = time.perf_counter()
    try:
        conv = program_ocr.convert(uploads, progress=report)
        result = _finish_conversion(conv, t0, report)
        _write_job(jid, {"stage": "done", "done": 1, "total": 1, "result": result})
    except Exception as e:
        import traceback
        err = _convert_error(e)
        _write_job(jid, {"stage": "error", "error": err.detail, "error_status": err.status_code,
                         "trace": traceback.format_exc()[-1500:] if err.status_code >= 500 else ""})


@router.post("/convert/start")
async def convert_start(files: list[UploadFile] = File(...)) -> dict:
    import multiprocessing

    _purge_old()
    _purge_jobs()
    uploads = await _read_uploads(files)
    jid = uuid.uuid4().hex
    _write_job(jid, {"stage": "queued", "done": 0, "total": 0})
    proc = multiprocessing.get_context("spawn").Process(target=_job_process, args=(jid, uploads), daemon=True)
    proc.start()
    _JOBS[jid] = {"proc": proc, "started": time.time()}
    return {"job_id": jid, "files": len(uploads)}


@router.post("/convert/from/{sid}")
async def convert_from_upload(sid: str) -> dict:
    """Convert a scanned PDF that was already uploaded, so it isn't sent twice."""
    import multiprocessing

    _check_id(sid)
    pdf = _DIR / f"{sid}.pdf"
    if not pdf.exists():
        raise HTTPException(404, "Upload expired — please upload the program again.")
    _purge_jobs()
    uploads = [("program.pdf", pdf.read_bytes())]
    jid = uuid.uuid4().hex
    _write_job(jid, {"stage": "queued", "done": 0, "total": 0})
    proc = multiprocessing.get_context("spawn").Process(target=_job_process, args=(jid, uploads), daemon=True)
    proc.start()
    _JOBS[jid] = {"proc": proc, "started": time.time()}
    return {"job_id": jid, "files": 1}


@router.get("/convert/job/{jid}")
def convert_job(jid: str):
    _check_id(jid)
    job = _read_job(jid)
    if job is None:
        raise HTTPException(404, "That conversion expired. Please upload again.")
    stage = job["stage"]
    proc = _JOBS.get(jid, {}).get("proc")
    if stage not in ("done", "error") and proc is not None and not proc.is_alive():
        job = {"stage": "error", "error": "The conversion stopped unexpectedly. Please try again.",
               "error_status": 500, "trace": f"child process exit code {proc.exitcode}"}
        stage = "error"
    lo, hi = _STAGES.get(stage, (100, 100))
    frac = job["done"] / job["total"] if job.get("total") else 0
    out = {"stage": stage, "done": job.get("done", 0), "total": job.get("total", 0),
           "percent": round(lo + (hi - lo) * frac) if stage in _STAGES else 100}
    if stage == "done":
        out["result"] = job["result"]
    elif stage == "error":
        trace = job.get("trace") or ""
        headers = {"x-hsh-error": trace[-900:].encode("ascii", "replace").decode().replace("\n", " | ")} if trace else None
        return JSONResponse({"stage": "error", "detail": job["error"]},
                            status_code=job["error_status"], headers=headers)
    return out


class HeaderIn(BaseModel):
    club_name: str = Field("", max_length=120)
    software_line: str = Field("", max_length=120)
    meet_title: str = Field("", max_length=160)
    session_title: str = Field("", max_length=160)


def _check_id(sid: str) -> None:
    if not sid.isalnum():
        raise HTTPException(400, "Bad id")


@router.post("/convert/{sid}/header")
async def update_header(sid: str, header: HeaderIn) -> dict:
    _check_id(sid)
    saved = _DIR / f"{sid}.convert.json"
    if not saved.exists():
        raise HTTPException(404, "Upload expired — please upload the program again.")
    data = json.loads(saved.read_text())
    data["header"].update(header.model_dump())
    conv = program_ocr.Conversion(lines=data["lines"], header=data["header"], checks=data["checks"],
                                  events=0, entries=0, pages_in=0)
    await asyncio.to_thread(program_ocr.write_pdf, conv, str(_DIR / f"{sid}.pdf"))
    saved.write_text(json.dumps(data))
    _LAYOUTS[sid] = await asyncio.to_thread(analyze_pdf, _DIR / f"{sid}.pdf")
    return {"header": data["header"], "clean_url": f"/v1/clean/{sid}?v={uuid.uuid4().hex[:6]}"}


@router.get("/convert/{sid}/crop")
def crop(sid: str, page: int, x0: int, y0: int, x1: int, y1: int):
    """A piece of the original photo or scan, for checking a flagged line by eye."""
    from fastapi.responses import Response
    from PIL import Image
    import io

    _check_id(sid)
    path = _DIR / f"{sid}.page{page}.jpg"
    if page < 1 or not path.exists():
        raise HTTPException(404, "That page image has expired. Please upload again.")
    with Image.open(path) as im:
        pad = 25
        box = (max(0, min(x0, x1) - pad), max(0, min(y0, y1) - pad),
               min(im.width, max(x0, x1) + pad), min(im.height, max(y0, y1) + pad))
        if box[2] <= box[0] or box[3] <= box[1]:
            raise HTTPException(400, "Bad crop")
        piece = im.crop(box)
        piece.thumbnail((1000, 1400))
        buf = io.BytesIO()
        piece.convert("RGB").save(buf, "JPEG", quality=85)
    return Response(buf.getvalue(), media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})


@router.get("/clean/{sid}")
def clean(sid: str, download: int = 0) -> FileResponse:
    _check_id(sid)
    path = _DIR / f"{sid}.pdf"
    if not path.exists():
        raise HTTPException(404, "Upload expired")
    return FileResponse(path, media_type="application/pdf", filename="meet-program.pdf",
                        content_disposition_type="attachment" if download else "inline")


class SelectionIn(BaseModel):
    kind: Literal["swimmer", "team"]
    text: str = Field(min_length=2, max_length=80)
    team: str | None = None
    color: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")


class HighlightIn(BaseModel):
    session_id: str
    selections: list[SelectionIn] = Field(min_length=1, max_length=40)


@router.post("/highlight")
async def highlight(req: HighlightIn) -> dict:
    pages = _layouts(req.session_id)
    paints: list[Paint] = []
    summary = []
    for sel in req.selections:
        res = find(pages, Query(sel.kind, sel.text.strip(), sel.team, sel.color))
        priority = 2 if sel.kind == "swimmer" else 1  # swimmer color beats team color
        paints += [Paint(h.page, h.x0, h.y0, h.x1, h.y1, sel.color, priority) for h in res.hits]
        rows = [h for h in res.hits if h.kind != "relay_row"] if sel.kind == "swimmer" else res.hits
        summary.append({
            "text": sel.text,
            "kind": sel.kind,
            "color": sel.color,
            "rows": len(rows),
            "relays": sum(1 for h in res.hits if h.kind == "leg"),
            "pages": sorted({h.page + 1 for h in res.hits}),
            # More than one distinct printed identity = maybe two different people.
            "identities": sorted(res.identities, key=lambda k: -res.identities[k]),
        })
    rid = uuid.uuid4().hex
    out = _DIR / f"{req.session_id}_{rid}.pdf"
    src = _DIR / f"{req.session_id}.pdf"
    await asyncio.to_thread(paint_pdf, src, out, paints)
    # Never hand back a copy whose content differs from what was uploaded.
    changed = await asyncio.to_thread(verify_unchanged, src, out)
    if changed:
        out.unlink(missing_ok=True)
        return JSONResponse(
            {"detail": "Something went wrong making your highlighted copy. Please try again."},
            status_code=500, headers={"x-hsh-error": "highlight changed the program: " + "; ".join(changed)[:800]})
    return {"result_url": f"/v1/result/{req.session_id}_{rid}", "summary": summary}


@router.get("/result/{result_id}")
def result(result_id: str, download: int = 0) -> FileResponse:
    if not all(c.isalnum() or c == "_" for c in result_id):
        raise HTTPException(400, "Bad id")
    path = _DIR / f"{result_id}.pdf"
    if not path.exists():
        raise HTTPException(404, "Result expired")
    # Inline so phones open it in the browser instead of saving to Downloads.
    return FileResponse(path, media_type="application/pdf", filename="highlighted-program.pdf",
                        content_disposition_type="attachment" if download else "inline")


_VIEWER = Path(__file__).resolve().parent.parent / "static" / "viewer.html"


@router.get("/view")
def view() -> FileResponse:
    """A PDF viewer page that works the same on iPhone, Android and desktop."""
    return FileResponse(_VIEWER, media_type="text/html")
