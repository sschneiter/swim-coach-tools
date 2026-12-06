"""Photo benchmark: how well do photos of a program work compared with the PDF itself?

For every fixture PDF (tests/fixtures/user and public):
  1. Answer key: the smart-find engine's hits on the real PDF, for every swimmer it lists.
  2. Simulated phone photos of each page, in several styles (see VARIANTS).
  3. Cloud Vision reads each photo (cached in bench/cache, so reruns are free and offline).
  4. photo_pdf.build_pdf turns the photos into a searchable PDF; the same engine searches it.
  5. Score: for each swimmer and page, rows found vs the answer key, and rows found that the
     answer key doesn't have (false hits).

Usage (from backend/, GOOGLE_APPLICATION_CREDENTIALS set for uncached pages):
  .venv/bin/python bench/photo_bench.py                 # run, print summary, compare with baseline
  .venv/bin/python bench/photo_bench.py --save-baseline # also make this run the new baseline
  .venv/bin/python bench/photo_bench.py --only ever_vs_valor --variants keystone --detail
Exit code 1 if any file/variant scores worse than the baseline.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import math
import random
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

import fitz  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

from app.services.finder import Query, find, suggest_index  # noqa: E402
from app.services.layout import analyze_page  # noqa: E402

FIXTURES = ROOT.parent / "tests" / "fixtures"
CACHE = ROOT / "cache"
RESULTS = ROOT / "results"
BASELINE = RESULTS / "baseline.json"

# Simulated photos. Each is deterministic for a given page (seeded), so Vision results cache.
VARIANTS = {
    # a screenshot or a clean scan
    "clean": dict(dpi=150, rotate=0.0, keystone=0.0, blur=0.0, jpeg=85, shade=0.0, crop=0.0),
    # a phone held a little crooked over the page
    "tilt": dict(dpi=150, rotate=3.0, keystone=0.0, blur=0.6, jpeg=75, shade=0.25, crop=0.0),
    # a posted sheet photographed at an angle, edge of the page cut off
    "keystone": dict(dpi=170, rotate=1.5, keystone=0.06, blur=0.9, jpeg=70, shade=0.35, crop=0.015),
}


def _perspective_coeffs(src, dst):
    """Coefficients for PIL's PERSPECTIVE transform mapping dst points to src points (8x8 solve)."""
    rows, rhs = [], []
    for (x, y), (u, v) in zip(dst, src):
        rows.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); rhs.append(u)
        rows.append([0, 0, 0, x, y, 1, -v * x, -v * y]); rhs.append(v)
    n = 8
    a = [r + [b] for r, b in zip(rows, rhs)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(a[r][i]))
        a[i], a[p] = a[p], a[i]
        for r in range(n):
            if r != i and a[i][i]:
                f = a[r][i] / a[i][i]
                a[r] = [x - f * y for x, y in zip(a[r], a[i])]
    return [a[i][n] / a[i][i] for i in range(n)]


def photograph(page: fitz.Page, style: dict, seed: int) -> bytes:
    """Render a PDF page and make it look like a phone photo of the printed page."""
    rnd = random.Random(seed)
    pix = page.get_pixmap(dpi=style["dpi"])
    img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
    W, H = img.size
    if style["keystone"]:
        k = style["keystone"] * W
        # the far (top) edge of the sheet looks narrower; the camera sits a bit to one side
        lean = rnd.uniform(-0.3, 0.3) * k
        dst = [(k + lean, 0), (W - k + lean, 0), (W, H), (0, H)]
        src = [(0, 0), (W, 0), (W, H), (0, H)]
        img = img.transform((W, H), Image.PERSPECTIVE, _perspective_coeffs(src, dst),
                            resample=Image.BICUBIC, fillcolor=(235, 232, 225))
    if style["rotate"]:
        ang = style["rotate"] * rnd.choice([-1, 1]) * rnd.uniform(0.6, 1.0)
        img = img.rotate(ang, resample=Image.BICUBIC, expand=False, fillcolor=(235, 232, 225))
    if style["shade"]:
        # uneven lighting: a soft gradient across the page
        shade = Image.new("L", (W, H))
        d = ImageDraw.Draw(shade)
        x0 = rnd.choice([0, W])
        for x in range(0, W, 8):
            d.rectangle([x, 0, x + 8, H], fill=int(255 * style["shade"] * abs(x - x0) / W))
        img = Image.composite(Image.new("RGB", (W, H), (60, 55, 50)), img, shade)
    if style["blur"]:
        img = img.filter(ImageFilter.GaussianBlur(style["blur"]))
    if style["crop"]:
        c = int(style["crop"] * W)
        img = img.crop((c, 0, W, H))  # the left edge of the page is out of frame
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=style["jpeg"])
    return buf.getvalue()


def ocr(jpegs: list[bytes]) -> list[dict]:
    """Cloud Vision for each image, cached by image hash."""
    CACHE.mkdir(parents=True, exist_ok=True)
    out: list[dict | None] = []
    todo = []
    for j in jpegs:
        f = CACHE / f"{hashlib.sha1(j).hexdigest()}.json.gz"
        if f.exists():
            out.append(json.loads(gzip.decompress(f.read_bytes())))
        else:
            out.append(None)
            todo.append(len(out) - 1)
    if todo:
        from app.services.program_ocr import vision
        got = vision.read_pages([jpegs[i] for i in todo])
        for i, res in zip(todo, got):
            f = CACHE / f"{hashlib.sha1(jpegs[i]).hexdigest()}.json.gz"
            f.write_bytes(gzip.compress(json.dumps(res).encode()))
            out[i] = res
    return out  # type: ignore[return-value]


def hit_counts(pages, people) -> dict[tuple[str, str, int], int]:
    """(name, team, page) -> number of entry/leg rows found."""
    out: Counter = Counter()
    for p in people:
        for h in find(pages, Query("swimmer", p.name, team=p.team or None)).hits:
            if h.kind != "relay_row":
                out[(p.name, p.team, h.page)] += 1
    return out


def run_one(args) -> dict:
    """Score one fixture PDF in one photo style."""
    pdf_path, variant = args
    from app.services.program_ocr.photo_pdf import build_pdf
    t0 = time.time()
    src = fitz.open(pdf_path)
    truth_pages = [analyze_page(p, i) for i, p in enumerate(src)]
    people, _ = suggest_index(truth_pages)
    want = hit_counts(truth_pages, people)
    seed0 = int(hashlib.sha1(f"{Path(pdf_path).name}:{variant}".encode()).hexdigest()[:8], 16)
    jpegs = [photograph(p, VARIANTS[variant], seed0 + i) for i, p in enumerate(src)]
    results = ocr(jpegs)
    pdf_bytes, repairs = build_pdf(jpegs, results)
    photo = fitz.open(stream=pdf_bytes, filetype="pdf")
    photo_pages = [analyze_page(p, i) for i, p in enumerate(photo)]
    got = hit_counts(photo_pages, people)
    found = sum(min(n, got.get(k, 0)) for k, n in want.items())
    extra = sum(max(0, n - want.get(k, 0)) for k, n in got.items())
    total = sum(want.values())
    missed = sorted(((k, n, got.get(k, 0)) for k, n in want.items() if got.get(k, 0) < n),
                    key=lambda t: (t[0][2], t[0][0]))
    extras = sorted(((k, want.get(k, 0), n) for k, n in got.items() if n > want.get(k, 0)),
                    key=lambda t: (t[0][2], t[0][0]))
    return {
        "file": Path(pdf_path).stem, "variant": variant, "pages": len(src), "swimmers": len(people),
        "rows": total, "found": found, "extra": extra,
        "recall": round(found / total, 4) if total else 1.0,
        "missed": [[k[0], k[1], k[2] + 1, n, g] for k, n, g in missed],
        "extras": [[k[0], k[1], k[2] + 1, n, g] for k, n, g in extras],
        "repairs": {f"{a} ({b})": v for (a, b), v in repairs.items()},
        "seconds": round(time.time() - t0, 1),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="fixture file stems to run")
    ap.add_argument("--variants", nargs="*", default=list(VARIANTS))
    ap.add_argument("--save-baseline", action="store_true")
    ap.add_argument("--detail", action="store_true", help="print every missed and extra row")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()

    pdfs = sorted(FIXTURES.glob("*/*.pdf"))
    if a.only:
        pdfs = [p for p in pdfs if p.stem in a.only]
    jobs = [(str(p), v) for p in pdfs for v in a.variants]
    # Vision calls happen inside workers; do the OCR-uncached jobs serially first would be slower,
    # so just run in parallel (each worker batches its own pages).
    with ProcessPoolExecutor(a.workers) as ex:
        res = list(ex.map(run_one, jobs))

    RESULTS.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    (RESULTS / f"run-{stamp}.json").write_text(json.dumps(res, indent=1))
    (RESULTS / "latest.json").write_text(json.dumps(res, indent=1))
    base = {(r["file"], r["variant"]): r for r in json.loads(BASELINE.read_text())} if BASELINE.exists() else {}

    worse = []
    print(f"{'file':32s} {'variant':9s} {'rows':>6s} {'found':>6s} {'recall':>7s} {'extra':>6s}  vs baseline")
    for r in sorted(res, key=lambda r: (r["file"], r["variant"])):
        b = base.get((r["file"], r["variant"]))
        delta = ""
        if b:
            dr, de = r["recall"] - b["recall"], r["extra"] - b["extra"]
            delta = f"{dr:+.2%} recall, {de:+d} extra"
            if dr < -1e-9 or de > 0:
                worse.append(r)
                delta += "  <-- WORSE"
        print(f"{r['file'][:32]:32s} {r['variant']:9s} {r['rows']:6d} {r['found']:6d} {r['recall']:7.2%} {r['extra']:6d}  {delta}")
        if a.detail:
            for m in r["missed"]:
                print(f"      missed p{m[2]} {m[0]} ({m[1]}): want {m[3]} got {m[4]}")
            for m in r["extras"]:
                print(f"      extra  p{m[2]} {m[0]} ({m[1]}): want {m[3]} got {m[4]}")
    for v in a.variants:
        rs = [r for r in res if r["variant"] == v]
        rows, found, extra = sum(r["rows"] for r in rs), sum(r["found"] for r in rs), sum(r["extra"] for r in rs)
        print(f"TOTAL {v:9s}: {found}/{rows} = {found / max(rows, 1):.2%} found, {extra} false extra")
    if a.save_baseline:
        merged = dict(base)
        merged.update({(r["file"], r["variant"]): r for r in res})
        BASELINE.write_text(json.dumps(list(merged.values()), indent=1))
        print("baseline saved")
    if worse:
        print(f"{len(worse)} file/variant results are worse than the baseline")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
