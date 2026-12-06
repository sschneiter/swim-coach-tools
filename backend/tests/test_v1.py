"""Regression tests for the v1 smart-find engine.

Each test pins down a real-world pattern found in the fixture programs.
Fixture PDFs are gitignored; tests skip when a file is missing.
"""

from __future__ import annotations

from pathlib import Path

import fitz
import pytest

from app.services.finder import Query, find, suggest_index
from app.services.layout import analyze_pdf
from app.services.painter import Paint, paint_pdf

FX = Path(__file__).parent / "fixtures"


def _pages(rel: str):
    path = FX / rel
    if not path.exists():
        pytest.skip(f"fixture missing: {rel}")
    return analyze_pdf(path)


def _kinds(res):
    out: dict[str, int] = {}
    for h in res.hits:
        out[h.kind] = out.get(h.kind, 0) + 1
    return out


def test_two_column_entries_and_relays():
    pages = _pages("user/mvcc_v_chcc.pdf")
    res = find(pages, Query("swimmer", "Cole Patterson"))
    k = _kinds(res)
    assert k.get("entry") == 3
    assert k.get("leg") == 2 and k.get("relay_row") == 2
    assert list(res.identities) == ["Patterson, Cole (CHCC-CO)"]


def test_typed_last_first_order_and_case():
    pages = _pages("user/mvcc_v_chcc.pdf")
    a = find(pages, Query("swimmer", "Patterson, Cole"))
    b = find(pages, Query("swimmer", "cole PATTERSON"))
    assert len(a.hits) == len(b.hits) == 7


def test_sibling_not_matched():
    pages = _pages("user/mvcc_v_chcc.pdf")
    res = find(pages, Query("swimmer", "Cole Patterson"))
    assert all("Owen" not in h.matched_name for h in res.hits)


def test_page_title_not_highlighted_for_team():
    pages = _pages("user/mvcc_v_chcc.pdf")
    res = find(pages, Query("team", "CHCC"))
    assert all("Meet Program" not in h.line_text for h in res.hits)
    assert len(res.hits) > 100


def test_three_column_truncated_first_name():
    pages = _pages("user/chcc_v_gcc_v_mvcc.pdf")
    res = find(pages, Query("swimmer", "Kileigh Ackerman"))
    assert _kinds(res).get("entry") == 3  # printed "Ackerman, Kileig"
    assert _kinds(res).get("leg") == 2  # printed in full on relay legs


def test_swimtopia_wrapped_name_and_exh():
    pages = _pages("public/swimtopia_dual_calhoun.pdf")
    assert find(pages, Query("swimmer", "Isabel Barrientos-Guijon")).hits
    assert find(pages, Query("swimmer", "Beckham Lavender")).hits  # "Lavender, EXH Beckham"


def test_swimtopia_short_header_does_not_hide_rows():
    pages = _pages("public/swimtopia_dual_calhoun.pdf")
    res = find(pages, Query("swimmer", "Oakley Allen"))
    entries = [h for h in res.hits if h.kind == "entry"]
    assert len(entries) == 2
    assert any(h.page == 4 and h.y0 < 80 for h in entries)  # row just under SwimTopia's header


def test_suffix_in_last_name():
    pages = _pages("public/swimtopia_dual_calhoun.pdf")
    assert find(pages, Query("swimmer", "Kevin Manis")).hits  # "Manis II, Kevin"


def test_first_last_format_and_glued_leg_numbers():
    pages = _pages("public/hs_state_ihsaa_sat.pdf")
    assert find(pages, Query("swimmer", "Garreth Thomas")).hits
    res = find(pages, Query("swimmer", "Landon Wendel"))  # printed "...Barents-Froman 128) Landon"
    assert _kinds(res).get("leg") == 1


def test_record_holders_never_highlighted():
    pages = _pages("public/summer_dual_bcc.pdf")
    assert not find(pages, Query("swimmer", "Jacob Kelly")).hits  # wrapped record line
    pages = _pages("public/hs_state_ihsaa_sat.pdf")
    assert not find(pages, Query("swimmer", "Will Modglin")).hits  # "State Record: ... Will Modglin"


def test_suggestions_prefer_full_names_and_clean_teams():
    people, teams = suggest_index(_pages("user/mtvernon_at_vc_jul15.pdf"))
    names = {p.name for p in people}
    assert "Castelo, Charlotte" in names and "Castelo, Charlo" not in names
    assert all(not t.endswith(",") for t, _ in teams)


def test_painter_bakes_highlights(tmp_path):
    src = FX / "user/mvcc_v_chcc.pdf"
    if not src.exists():
        pytest.skip("fixture missing")
    pages = analyze_pdf(src)
    res = find(pages, Query("swimmer", "Cole Patterson"))
    out = tmp_path / "out.pdf"
    n = paint_pdf(src, out, [Paint(h.page, h.x0, h.y0, h.x1, h.y1, "#F48FB1", 2) for h in res.hits])
    assert n == len(res.hits)
    with fitz.open(out) as doc:
        assert all(len(list(p.annots())) == 0 for p in doc)  # baked into content
        assert doc[1].get_text().count("Patterson, Cole") >= 1  # text intact


def test_relays_found_when_suggestion_carries_team_code():
    """Bug report: picking "De Jager, Zander (EVER-CO)" from suggestions missed relays,
    because relay rows print the team as "Evergreen-CO"."""
    pages = _pages("user/ever_b24_vs_awest_updated.pdf")
    res = find(pages, Query("swimmer", "De Jager, Zander", team="EVER-CO"))
    k = _kinds(res)
    assert k.get("entry") == 2
    assert k.get("leg") == 2 and k.get("relay_row") == 2


def test_team_filter_still_separates_same_name_entries():
    pages = _pages("user/ever_b24_vs_awest_updated.pdf")
    res = find(pages, Query("swimmer", "De Jager, Zander", team="AWST"))
    assert not [h for h in res.hits if h.kind == "entry"]


def test_team_highlight_includes_relays_spelled_differently():
    """Entries say AWST-CO, relay rows say Awest-CO; the program links them via relay legs."""
    pages = _pages("user/ever_b24_vs_awest_updated.pdf")
    k = _kinds(find(pages, Query("team", "AWST-CO")))
    assert k.get("team_row") == 27 and k.get("relay_row") == 7


def test_relay_only_meet_lists_teams():
    people, teams = suggest_index(_pages("user/b25_relay_program.pdf"))
    names = [t for t, _ in teams]
    assert "5A-Ralston Valley" in names
    pages = _pages("user/b25_relay_program.pdf")
    assert _kinds(find(pages, Query("team", "5A-Ralston Valley"))).get("relay_row", 0) > 5


def test_first_last_with_suffix():
    pages = _pages("public/hs_state_ihsaa_sat.pdf")  # "Anthony Adams, Jr. 12 Fishers"
    assert find(pages, Query("swimmer", "Anthony Adams")).hits
    people, _ = suggest_index(pages)
    assert not any(p.name.startswith("Adams, Jr") for p in people)


def test_record_lines_with_full_dates_not_highlighted():
    pages = _pages("public/ncaa_d1_trials_program.pdf")  # "NCAA: 1:35.37 3/30/2024 Destin Lasco"
    res = find(pages, Query("swimmer", "Destin Lasco"))
    assert [h.kind for h in res.hits] == ["entry"]
    assert res.hits[0].line_text.startswith("5 Lasco")


def _tiny_pdf(tmp_path, rows):
    """A one-column PDF with the given text rows, for patterns no fixture has."""
    doc = fitz.open()
    page = doc.new_page()
    for i, row in enumerate(rows):
        page.insert_text((40, 60 + 14 * i), row, fontsize=10)
    path = tmp_path / "tiny.pdf"
    doc.save(path)
    return analyze_pdf(path)


def test_one_letter_first_name_is_not_an_exhibition_mark(tmp_path):
    pages = _tiny_pdf(tmp_path, ["Event 3 Girls 8 & Under 25 SC Meter Freestyle",
                                 "Heat 1 of 1 Finals", "5 Zarlengo, X 8 PINE-RE 23.25 DIV1",
                                 "6 Lavender, X Beckham 9 CAL 25.10"])
    assert len(find(pages, Query("swimmer", "Zarlengo, X")).hits) == 1
    assert len(find(pages, Query("swimmer", "Beckham Lavender")).hits) == 1  # X = exhibition here


def test_row_without_lane_under_cut_off_heat_header_is_content(tmp_path):
    # A photo's edge cut off "Heat" and the lane number.
    pages = _tiny_pdf(tmp_path, ["Swim Club", "3 (#31 Girls 11-12 100 Yard Freestyle)",
                                 "Scheeringa, Amelia R 12 MSC-IN 1:35.45",
                                 "2 Skinner, Layla L 11 LDSC-IN 1:29.13"])
    assert len(find(pages, Query("swimmer", "Amelia Scheeringa")).hits) == 1


def test_health_reports_the_deployed_version():
    """The worker compares this with the version it deployed (see deploy.sh)."""
    from fastapi.testclient import TestClient

    from app.main_v1 import VERSION, app

    r = TestClient(app).get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "version": VERSION}
