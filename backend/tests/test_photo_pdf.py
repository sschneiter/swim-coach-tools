"""Real photos -> searchable PDF -> the standard smart-find engine.

Uses real photos (photo2program/test-*) with their saved Cloud Vision responses
(tests/fixtures/ocr/*), so it runs offline. Every swimmer's entries and relay legs in the
reference program must be found, with no false hits.

  pent    7 iPhone screenshots of a high school program (reference: the rebuilt program,
          whose sample heats were checked by hand)
  turkey  3 angled photos of a posted 3-column program (reference: hand-checked answer key)
  champ   a 14-page scan (reference: approved rebuilt program)
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import fitz
import pytest

from app.services.finder import Query, find
from app.services.layout import analyze_page
from app.services.program_ocr import vision
from app.services.program_ocr.convert import from_vision
from app.services.program_ocr.photo_pdf import build_pdf

BACKEND = Path(__file__).resolve().parent.parent
FX = BACKEND / "tests" / "fixtures" / "ocr"
PHOTOS = {"pent": "test-pent", "turkey": "test-out", "champ": "test-champ"}


def _reference(name: str) -> list[str]:
    if name == "turkey":
        return (FX / "turkey" / "answer-key.txt").read_text().splitlines()
    if name == "champ":
        return (FX / "champ" / "approved-program.txt").read_text().splitlines()
    files = sorted((FX / name).glob("[0-9]*.json"), key=lambda p: int(p.stem))
    return from_vision([json.loads(f.read_text()) for f in files]).lines


def _photo_pages(name: str):
    folder = BACKEND.parent / "photo2program" / PHOTOS[name]
    files = sorted((p for p in folder.glob("*") if p.stem.isdigit()
                    and p.suffix.lower() in (".jpg", ".jpeg", ".png")), key=lambda p: int(p.stem))
    if not files:
        pytest.skip(f"photos missing: {folder}")
    jpegs = [vision.to_jpeg(f.read_bytes()) for f in files]
    results = [json.loads((FX / name / f"{f.stem}.json").read_text()) for f in files]
    pdf, _ = build_pdf(jpegs, results)
    doc = fitz.open(stream=pdf, filetype="pdf")
    return [analyze_page(p, i) for i, p in enumerate(doc)]


@pytest.mark.parametrize("name", ["pent", "turkey", "champ"])
def test_photos_find_every_swimmer_with_no_false_hits(name):
    pages = _photo_pages(name)
    want, team = Counter(), {}
    for ln in _reference(name):
        p = ln.split("|")
        if p[0] == "L":
            want[p[2]] += 1
            team[p[2]] = p[4]
        elif p[0] == "M":
            for f in p[1:]:
                nm = re.sub(r"^\d\)\s*", "", re.sub(r"\s+\d+$", "", f.strip()))
                if nm:
                    want[nm] += 1
    short, extra = [], []
    for nm, n in want.items():
        hits = find(pages, Query("swimmer", nm, team=team.get(nm))).hits
        got = sum(1 for h in hits if h.kind != "relay_row")
        if got < n:
            short.append((nm, n, got))
        elif got > n:
            extra.append((nm, n, got))
    assert not short and not extra, f"short {short[:5]}, extra {extra[:5]}"
