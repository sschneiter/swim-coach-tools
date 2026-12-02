"""Command-line converter: photos or a scanned PDF -> clean Meet Manager-style PDF.

Usage (from backend/, with GOOGLE_APPLICATION_CREDENTIALS set):
  .venv/bin/python ../photo2program/run.py OUT.pdf PHOTO_OR_PDF [...]
Writes OUT.pdf, plus OUT/program.txt and OUT/checks.txt for review.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.services.program_ocr.convert import convert, write_pdf  # noqa: E402


def main():
    out_pdf = Path(sys.argv[1]).expanduser()
    inputs = [Path(p) for p in sys.argv[2:]]
    work = out_pdf.with_suffix("")
    work.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    conv = convert([(p.name, p.read_bytes()) for p in inputs])
    t = time.time()
    pages = write_pdf(conv, str(out_pdf))
    conv.timings["render pdf"] = round(time.time() - t, 2)
    (work / "program.txt").write_text("\n".join(conv.lines) + "\n")
    (work / "checks.txt").write_text("\n".join(conv.checks) + "\n")
    (work / "header.json").write_text(json.dumps(conv.header, indent=1))
    print(f"{conv.pages_in} pages in -> {pages} pages out, {conv.events} events, "
          f"{conv.entries} entries -> {out_pdf}")
    for k, v in conv.timings.items():
        print(f"  {k:18s} {v:5.1f}s")
    print(f"  {'total':18s} {time.time() - t0:5.1f}s")
    print(f"header: {conv.header}")
    print(f"{len(conv.checks)} things to check:")
    for c in conv.checks:
        print("  -", c)


if __name__ == "__main__":
    main()
