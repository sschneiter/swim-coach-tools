"""Regression tests for reading photos and scans of meet programs, and for highlighting.

Fixtures (tests/fixtures/ocr/) are saved Cloud Vision responses, so these tests run
offline and never call Google.

  turkey/  3 iPhone photos of a posted program; answer-key.txt was checked by hand,
           entry by entry, against the photos (375 entries).
  pent/    7 iPhone screenshots of a high school meet program (no age groups, school
           names as teams); answer-key-partial.txt has 5 heats checked by hand.
  champ/   a 14-page scanned championship program; approved-program.txt is the output
           as of 2026-11-16, spot-checked line by line against pages 1 and 6 of the scan.

If a parser change is meant to change the championship output, review the difference
and then refresh the approved files with:
  .venv/bin/python tests/test_program_ocr.py --approve
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.program_ocr.convert import from_vision  # noqa: E402

FX = Path(__file__).parent / "fixtures" / "ocr"


def load_pages(name: str) -> list[dict]:
    files = sorted((FX / name).glob("[0-9]*.json"), key=lambda p: int(p.stem))
    return [json.loads(f.read_text()) for f in files]


def entries(lines: list[str]) -> dict:
    """Entry-level view of a program: (event, heat, lane or 'M', name) -> rest."""
    out, ev, heat = {}, None, None
    for line in lines:
        p = line.rstrip("\n").split("|")
        if p[0] in ("E", "R"):
            ev = "#" + re.search(r"\d+", p[1]).group(0)
        elif p[0] == "H":
            heat = p[1].split()[1]
        elif p[0] in ("L", "T"):
            rest = tuple(p[3:])
            out[(ev, heat, p[1], p[2])] = rest[:-1] if rest and rest[-1] == "" else rest
        elif p[0] == "M":
            out[(ev, heat, "M", p[1])] = (p[2] if len(p) > 2 else "",)
    return out


@pytest.fixture(scope="module")
def turkey():
    return from_vision(load_pages("turkey"))


@pytest.fixture(scope="module")
def pent():
    return from_vision(load_pages("pent"))


@pytest.fixture(scope="module")
def champ():
    return from_vision(load_pages("champ"))


# --- accuracy -------------------------------------------------------------------

def test_turkey_matches_hand_checked_answer_key(turkey):
    key = entries((FX / "turkey" / "answer-key.txt").read_text().splitlines())
    got = entries(turkey.lines)
    missing = sorted(set(key) - set(got))
    wrong = sorted(k for k in set(key) & set(got) if key[k] != got[k])
    extra = sorted(set(got) - set(key))
    assert not missing and not wrong and not extra, (
        f"missing {missing[:5]}, wrong {[(k, key[k], got[k]) for k in wrong[:5]]}, extra {extra[:5]}")


def test_turkey_events_heats_and_start_times_match(turkey):
    key = [ln for ln in (FX / "turkey" / "answer-key.txt").read_text().splitlines() if ln[:2] in ("E|", "R|", "H|")]
    got = [ln for ln in turkey.lines if ln[:2] in ("E|", "R|", "H|")]
    assert got == key


def test_champ_matches_approved_output(champ):
    approved = (FX / "champ" / "approved-program.txt").read_text().splitlines()
    assert champ.lines == approved


def test_champ_checks_match_approved(champ):
    assert champ.checks == json.loads((FX / "champ" / "approved-checks.json").read_text())


def test_entry_counts(turkey, champ):
    assert (turkey.events, turkey.entries) == (26, 353)
    assert (champ.events, champ.entries) == (76, 717)


def test_pent_matches_hand_checked_heats(pent):
    """High school format: no age group in event titles, blank ages, school names as teams."""
    key = entries((FX / "pent" / "answer-key-partial.txt").read_text().splitlines())
    got = entries(pent.lines)
    missing = sorted(set(key) - set(got))
    wrong = sorted(k for k in set(key) & set(got) if key[k] != got[k])
    assert not missing and not wrong, (
        f"missing {missing[:5]}, wrong {[(k, key[k], got[k]) for k in wrong[:5]]}")


def test_pent_counts(pent):
    # Counted by hand from the 7 screenshots: 10 events, 51 heats, 466 swimmers. One row
    # (#3 heat 3 lane 8, Scott, Skylar) is garbled by Cloud Vision ("6456" for "14"), so it
    # is left out and flagged for review instead of guessed.
    heats = [ln for ln in pent.lines if ln.startswith("H|")]
    assert (pent.events, len(heats), pent.entries) == (10, 51, 465)
    assert any(c.startswith("#3 heat 3: unread text: 8 Scott, Skylar") for c in pent.checks)
    assert not any("start time missing" in c for c in pent.checks)


def test_photos_in_any_order_give_the_same_program(pent):
    from app.services.program_ocr.convert import page_order
    pages = load_pages("pent")
    shuffled = [pages[i - 1] for i in (2, 6, 7, 1, 4, 5, 3)]  # camera-roll order from a real upload
    order = page_order(shuffled)
    assert from_vision([shuffled[i] for i in order]).lines == pent.lines


def test_page_order_keeps_upload_order_when_numbers_are_unclear():
    from app.services.program_ocr.convert import page_order
    pages = load_pages("pent")
    same = [pages[2], pages[0], pages[2]]  # two pages both say "Page 3"
    assert page_order(same) == [0, 1, 2]
    blank = copy.deepcopy([pages[1], pages[0]])
    blank[0]["textAnnotations"][0]["description"] = "no page number here"
    assert page_order(blank) == [0, 1]


# --- the checks must stay quiet on good input ----------------------------------

@pytest.mark.parametrize("name", ["turkey", "champ", "pent"])
def test_good_programs_have_full_coverage_and_no_gaps(name, turkey, champ, pent):
    conv = {"turkey": turkey, "champ": champ, "pent": pent}[name]
    assert min(conv.coverage.values()) >= 0.95
    noisy = [c for c in conv.checks if c.startswith("Page") or "is missing" in c
             or "not in this program" in c or "no entries" in c or "merged" in c]
    assert noisy == []


# --- ...and speak up on bad input ----------------------------------------------

def test_missing_page_is_flagged():
    pages = load_pages("champ")
    conv = from_vision(pages[:6] + pages[7:])  # page 7 left out
    assert any("heat 3 of 3 is missing" in c for c in conv.checks)
    assert any("not in this program" in c for c in conv.checks)


def test_unreadable_column_is_flagged():
    pages = copy.deepcopy(load_pages("champ"))
    words = pages[2]["textAnnotations"]
    xs = sorted(a["boundingPoly"]["vertices"][0].get("x", 0) for a in words[1:])
    mid = xs[len(xs) // 2]
    for a in words[1:]:  # break every team code in the right-hand column of page 3
        if a["boundingPoly"]["vertices"][0].get("x", 0) > mid and a["description"] == "-":
            a["description"] = "~"
    conv = from_vision(pages)
    assert conv.coverage[3] < 0.95
    assert any(c.startswith("Page 3: only") for c in conv.checks)
    assert any("no entries were read" in c for c in conv.checks)


# --- highlighting never changes the program ------------------------------------

def _all_fixture_pdfs():
    return sorted(p for p in (Path(__file__).parent / "fixtures").rglob("*.pdf"))


@pytest.mark.parametrize("src", _all_fixture_pdfs(), ids=lambda p: p.stem[:30])
def test_highlighting_leaves_program_unchanged(src, tmp_path):
    from app.services.finder import Query, find, suggest_index
    from app.services.layout import analyze_pdf
    from app.services.painter import Paint, paint_pdf, verify_unchanged

    try:
        pages = analyze_pdf(src)
    except Exception:
        pytest.skip("fixture can't be opened")
    people, teams = suggest_index(pages)
    queries = [Query("team", t, None, "#90CAF9") for t, _ in teams[:2]]
    queries += [Query("swimmer", p.name, p.team, "#F48FB1") for p in people[:3]]
    paints = [Paint(h.page, h.x0, h.y0, h.x1, h.y1, "#90CAF9", 1)
              for q in queries for h in find(pages, q).hits]
    out = tmp_path / "out.pdf"
    paint_pdf(src, out, paints)
    assert verify_unchanged(src, out) == []


if __name__ == "__main__" and "--approve" in sys.argv:
    conv = from_vision(load_pages("champ"))
    (FX / "champ" / "approved-program.txt").write_text("\n".join(conv.lines) + "\n")
    (FX / "champ" / "approved-checks.json").write_text(json.dumps(conv.checks, indent=1))
    print(f"Approved: {conv.events} events, {conv.entries} entries, {len(conv.checks)} checks")
