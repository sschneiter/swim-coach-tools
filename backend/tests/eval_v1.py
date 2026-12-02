"""Score the v1 smart-find engine against every fixture program.

For a deterministic sample of swimmers in each program, compare:
  ours  = rows the engine highlights for that swimmer (entries + relay legs)
  naive = occurrences of the exact printed name found by PyMuPDF text search

Agreement is a sanity signal, not ground truth: naive search also counts
record lines and misses wrapped/truncated names. Every disagreement is listed
so a human (or Claude) can look at it and decide which side was right.

Run:  .venv/bin/python tests/eval_v1.py [--png OUTDIR] [--per-file N]
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.finder import Query, find, suggest_index  # noqa: E402
from app.services.layout import analyze_pdf  # noqa: E402
from app.services.painter import Paint, paint_pdf  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"


def naive_count(doc: fitz.Document, printed_name: str) -> int:
    """Exact-text occurrences, tolerant of narrow-column first-name truncation."""
    last, _, first = printed_name.partition(",")
    first = first.strip()
    probe = f"{last}, {first[:5]}" if first else printed_name
    n = 0
    for page in doc:
        n += len(page.search_for(probe))
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", type=Path, help="write one highlighted sample page per program here")
    ap.add_argument("--per-file", type=int, default=8)
    args = ap.parse_args()

    total = agree = 0
    disagreements: list[str] = []
    print(f"{'program':34} {'pages':>5} {'cols':>6} {'scan':>4} {'names':>5} {'teams':>5} "
          f"{'agree':>7} {'secs':>5}")
    for pdf in sorted(FIXTURES.glob("*/*.pdf")):
        t0 = time.perf_counter()
        pages = analyze_pdf(pdf)
        people, teams = suggest_index(pages)
        dt = time.perf_counter() - t0
        doc = fitz.open(pdf)
        step = max(1, len(people) // args.per_file)
        sample = [p for p in people[::step] if p.count >= 1][: args.per_file]
        f_agree = 0
        for s in sample:
            res = find(pages, Query("swimmer", s.name))
            ours = sum(1 for h in res.hits if h.kind in ("entry", "leg"))
            naive = naive_count(doc, s.name)
            total += 1
            if ours == naive:
                agree += 1
                f_agree += 1
            else:
                disagreements.append(f"{pdf.name}: {s.name!r} ours={ours} naive={naive}")
        cols = sorted({len(p.columns) for p in pages})
        scans = sum(p.is_scan for p in pages)
        print(f"{pdf.name:34} {len(pages):5} {str(cols):>6} {scans:4} {len(people):5} "
              f"{len(teams):5} {f_agree:3}/{len(sample):<3} {dt:5.2f}")
        if args.png and sample:
            args.png.mkdir(parents=True, exist_ok=True)
            res = find(pages, Query("swimmer", sample[len(sample) // 2].name))
            if res.hits:
                out = args.png / f"{pdf.stem}.pdf"
                paint_pdf(pdf, out, [Paint(h.page, h.x0, h.y0, h.x1, h.y1, "#F48FB1", 2)
                                     for h in res.hits])
                pg = res.hits[0].page
                fitz.open(out)[pg].get_pixmap(dpi=90).save(args.png / f"{pdf.stem}_p{pg + 1}.png")
        doc.close()

    print(f"\nAgreement with exact-text search: {agree}/{total} ({100 * agree / max(1, total):.0f}%)")
    if disagreements:
        print("\nDisagreements to review:")
        for d in disagreements:
            print("  " + d)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
