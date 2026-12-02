"""Google Cloud Vision text detection for meet program photos and scans.

Credentials, first match wins:
  GOOGLE_VISION_SA_JSON            the service account JSON itself (Cloudflare secret)
  GOOGLE_APPLICATION_CREDENTIALS   path to the service account JSON file (local runs)
"""
from __future__ import annotations

import base64
import concurrent.futures as cf
import io
import json
import os

import google.auth.transport.requests
import requests
from google.oauth2 import service_account
from PIL import Image, ImageOps

try:  # iPhone photos (HEIC); browsers usually send JPEG, but desktop uploads may not
    from pillow_heif import register_heif_opener

    register_heif_opener()
except ImportError:
    pass

# Ask only for word boxes; the per-letter detail is large and unused.
ENDPOINT = "https://vision.googleapis.com/v1/images:annotate?fields=responses(textAnnotations,error)"
SCOPES = ["https://www.googleapis.com/auth/cloud-vision"]
MAX_SIDE = 3000


class VisionNotConfigured(RuntimeError):
    pass


def pages_from_upload(filename: str, data: bytes) -> list[bytes]:
    """One image per page: a PDF yields its pages, a photo yields itself."""
    if data.startswith(b"%PDF"):
        import pymupdf

        doc = pymupdf.open(stream=data, filetype="pdf")
        out = []
        for page in doc:
            imgs = page.get_images()
            if len(imgs) == 1:  # a scanned page: use the scan itself
                out.append(doc.extract_image(imgs[0][0])["image"])
            else:
                out.append(page.get_pixmap(dpi=200).tobytes("jpeg"))
        return out
    return [data]


def to_jpeg(data: bytes) -> bytes:
    """Upright RGB JPEG, longest side at most MAX_SIDE pixels."""
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=90)
    return buf.getvalue()


def _credentials():
    raw = os.environ.get("GOOGLE_VISION_SA_JSON")
    if raw:
        return service_account.Credentials.from_service_account_info(json.loads(raw), scopes=SCOPES)
    path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if path and os.path.exists(path):
        return service_account.Credentials.from_service_account_file(path, scopes=SCOPES)
    raise VisionNotConfigured("Google Cloud Vision credentials are not set up.")


def access_token() -> str:
    creds = _credentials()
    creds.refresh(google.auth.transport.requests.Request())
    return creds.token


def annotate(token: str, jpeg: bytes) -> dict:
    body = {"requests": [{
        "image": {"content": base64.b64encode(jpeg).decode()},
        "features": [{"type": "DOCUMENT_TEXT_DETECTION"}],
        "imageContext": {"languageHints": ["en"]},
    }]}
    r = requests.post(ENDPOINT, json=body, timeout=60,
                      headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()
    resp = r.json()["responses"][0]
    if "error" in resp:
        raise RuntimeError(resp["error"].get("message", "Cloud Vision error"))
    return resp


def read_pages(jpegs: list[bytes], on_page=None) -> list[dict]:
    """Run Cloud Vision on every page at once; on_page(done, total) after each page."""
    token = access_token()
    results: list[dict | None] = [None] * len(jpegs)
    with cf.ThreadPoolExecutor(min(len(jpegs), 16) or 1) as ex:
        futures = {ex.submit(annotate, token, j): i for i, j in enumerate(jpegs)}
        for done, fut in enumerate(cf.as_completed(futures), 1):
            results[futures[fut]] = fut.result()
            if on_page:
                on_page(done, len(jpegs))
    return results  # type: ignore[return-value]
