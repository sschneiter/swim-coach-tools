"""Slim entrypoint for public deployment: only the v1 smart-find engine.

No Claude, Stripe, or Supabase code is imported, so no secrets are needed.
Run: uvicorn app.main_v1:app --port 8080
"""

from __future__ import annotations

from pathlib import Path

import traceback

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse

from app.routes import v1

app = FastAPI(title="Heat Sheet Helper", docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(v1.router)


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    """Friendly message for people; the technical detail goes to the error log via the worker."""
    trace = traceback.format_exc()
    print(trace, flush=True)  # also visible in Cloudflare's container logs
    summary = trace[-900:].encode("ascii", "replace").decode().replace("\n", " | ")
    return JSONResponse({"detail": "Something went wrong on our side. Please try again."},
                        status_code=500, headers={"x-hsh-error": summary})

_page = Path(__file__).parent / "static" / "v1.html"

# Git version this image was built from; deploy.sh writes app/VERSION before building.
_version_file = Path(__file__).parent / "VERSION"
VERSION = _version_file.read_text().strip() if _version_file.exists() else "dev"


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(_page)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": VERSION}
