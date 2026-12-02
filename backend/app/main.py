"""FastAPI entrypoint.

Run locally with:
    uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

import logging
import os
import time
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.config import get_settings
from app.routes import billing, extract, highlight, local, me, v1

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s — %(message)s")

settings = get_settings()
app = FastAPI(title="Swim Meet Program Reader")

# Lovable hosts the frontend on a different origin (e.g. *.lovable.app) so
# we need CORS. Lock this down to your actual Lovable URL in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
    allow_credentials=False,
)

app.include_router(extract.router)
app.include_router(highlight.router)
app.include_router(billing.router)
app.include_router(me.router)
app.include_router(local.router)
app.include_router(v1.router)

# Serve the local-test single-page UI at /. Using FileResponse instead of
# StaticFiles(html=True) — the latter mounts as a catch-all and shadows
# /health and other routes.
_static = Path(__file__).parent / "static"


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    """v1: smart find, then highlight (no AI)."""
    return FileResponse(_static / "v1.html")


@app.get("/legacy", include_in_schema=False)
def legacy() -> FileResponse:
    """The original Claude-extraction UI, kept for comparison."""
    return FileResponse(_static / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# /version — quick way to confirm the server has the latest code.
#
# `started_at` is the unix time this Python process booted. With uvicorn
# --reload, every code edit kills the process and starts a new one, so a
# newer started_at means your latest edits are running.
#
# `latest_source_mtime` is the most-recent mtime of any .py file under app/,
# so you can see at a glance whether the running code matches your last save.
# ---------------------------------------------------------------------------
_PROCESS_STARTED_AT = time.time()
_APP_DIR = Path(__file__).parent


def _latest_source_mtime() -> float:
    latest = 0.0
    for root, _dirs, files in os.walk(_APP_DIR):
        for f in files:
            if f.endswith(".py"):
                p = Path(root) / f
                m = p.stat().st_mtime
                if m > latest:
                    latest = m
    return latest


@app.get("/version")
def version() -> dict[str, float | str]:
    latest = _latest_source_mtime()
    return {
        "started_at": _PROCESS_STARTED_AT,
        "started_iso": time.strftime("%H:%M:%S", time.localtime(_PROCESS_STARTED_AT)),
        "latest_source_mtime": latest,
        "latest_source_iso": time.strftime("%H:%M:%S", time.localtime(latest)),
        "in_sync": _PROCESS_STARTED_AT >= latest,
    }
