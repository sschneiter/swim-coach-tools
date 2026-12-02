"""Write colored highlight annotations onto a meet program PDF.

The /highlight contract accepts a list of selections like:

    [{"kind": "swimmer", "id": "s_3", "color": "#F48FB1"},
     {"kind": "team",    "id": "t_1", "color": "#90CAF9"}]

Color resolution rule (per the approved plan):
- A team selection paints every swimmer on that team in the team color.
- An individual swimmer selection overrides their team color.
- The team header string itself is also highlighted in the team color.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import fitz

from app.models import ExtractionResult, Selection

if TYPE_CHECKING:
    from app.services.llm_highlight import HighlightPlan

log = logging.getLogger(__name__)


def hex_to_rgb(h: str) -> tuple[float, float, float]:
    """Convert '#RRGGBB' to a 0.0–1.0 RGB tuple for PyMuPDF."""
    h = h.lstrip("#")
    if len(h) != 6:
        raise ValueError(f"Expected 6-char hex color, got {h!r}")
    return (
        int(h[0:2], 16) / 255.0,
        int(h[2:4], 16) / 255.0,
        int(h[4:6], 16) / 255.0,
    )


def _resolve_targets(
    extraction: ExtractionResult,
    selections: list[Selection],
) -> tuple[dict[str, tuple[float, float, float]], dict[str, tuple[float, float, float]]]:
    """Return (name_to_color, team_header_to_color).

    Applies team selections first, then swimmer selections so individual
    color picks override team colors.
    """
    swimmer_by_id = {s.id: s for s in extraction.swimmers}
    team_by_id = {t.id: t for t in extraction.teams}

    # Build a normalized team-name → swimmers map so we can resolve team selections.
    team_to_swimmers: dict[str, list[str]] = {}
    for sw in extraction.swimmers:
        if sw.team:
            team_to_swimmers.setdefault(sw.team.strip().casefold(), []).append(sw.name)

    name_to_color: dict[str, tuple[float, float, float]] = {}
    team_header_to_color: dict[str, tuple[float, float, float]] = {}

    # Pass 1: team selections.
    for sel in selections:
        if sel.kind != "team":
            continue
        team = team_by_id.get(sel.id)
        if team is None:
            log.warning("Unknown team id in selection: %s", sel.id)
            continue
        rgb = hex_to_rgb(sel.color)
        team_header_to_color[team.name] = rgb
        for swimmer_name in team_to_swimmers.get(team.name.strip().casefold(), []):
            name_to_color[swimmer_name] = rgb

    # Pass 2: individual swimmer selections override.
    for sel in selections:
        if sel.kind != "swimmer":
            continue
        swimmer = swimmer_by_id.get(sel.id)
        if swimmer is None:
            log.warning("Unknown swimmer id in selection: %s", sel.id)
            continue
        name_to_color[swimmer.name] = hex_to_rgb(sel.color)

    return name_to_color, team_header_to_color


def highlight_pdf(
    input_path: str | Path,
    output_path: str | Path,
    extraction: ExtractionResult,
    selections: list[Selection],
) -> int:
    """Add colored highlight annotations to `input_path` and save to `output_path`.

    Returns the total number of annotations added.
    """
    in_path = Path(input_path)
    out_path = Path(output_path)
    if not in_path.exists():
        raise FileNotFoundError(in_path)

    name_to_color, team_header_to_color = _resolve_targets(extraction, selections)

    if not name_to_color and not team_header_to_color:
        log.info("No selections — copying PDF unchanged.")

    annotation_count = 0
    doc = fitz.open(in_path)
    try:
        # We search each page once per target string. For a typical 30-page
        # program with ~200 swimmers (worst case), this is ~6000 search_for
        # calls — still well under a second total because PyMuPDF searches
        # are very fast.
        for page in doc:
            for name, rgb in name_to_color.items():
                annotation_count += _annotate_name(page, name, rgb)
            for team_name, rgb in team_header_to_color.items():
                annotation_count += _annotate_name(page, team_name, rgb)

        doc.save(out_path, garbage=4, deflate=True)
    finally:
        doc.close()

    log.info("Wrote %s annotations to %s", annotation_count, out_path)
    return annotation_count


def _annotate_name(page: fitz.Page, needle: str, rgb: tuple[float, float, float]) -> int:
    """Find every bbox of `needle` on `page` and add a highlight annotation."""
    if not needle:
        return 0
    quads = page.search_for(needle, quads=True)
    if not quads:
        return 0
    count = 0
    for quad in quads:
        annot = page.add_highlight_annot(quad)
        # set_colors(stroke=...) is what governs the highlight color for
        # highlight annotations in PyMuPDF.
        annot.set_colors(stroke=rgb)
        annot.set_opacity(0.4)
        annot.update()
        count += 1
    return count


# ---------------------------------------------------------------------------
# Full-line highlighting driven by an LLM-produced plan.
# ---------------------------------------------------------------------------


@dataclass
class AppliedHighlight:
    """One entry from a HighlightPlan, paired with how it was actually applied."""

    page: int
    line_text: str
    color: str
    reason: str
    applied: bool       # did we find the line and annotate it?
    matched_text: str   # the full text of the line we ended up highlighting (for verify)


def apply_highlight_plan(
    input_path: str | Path,
    output_path: str | Path,
    plan: list["HighlightPlan"],
) -> list[AppliedHighlight]:
    """Apply a Claude-generated plan: full-row highlights, returning per-item status."""
    in_path = Path(input_path)
    out_path = Path(output_path)
    if not in_path.exists():
        raise FileNotFoundError(in_path)

    applied: list[AppliedHighlight] = []
    doc = fitz.open(in_path)
    try:
        # Pre-fetch line geometry per page so we don't repeat get_text("dict") work.
        line_index: dict[int, list[dict]] = {}
        for idx, page in enumerate(doc, start=1):
            line_index[idx] = _index_lines(page)

        for item in plan:
            page_idx = item.page
            if page_idx < 1 or page_idx > doc.page_count:
                log.warning("Plan item references missing page %s: %s", page_idx, item.reason)
                applied.append(_miss(item))
                continue
            page = doc[page_idx - 1]
            hits = page.search_for(item.line_text)
            if not hits:
                log.info("No match for %r on p%d", item.line_text[:40], page_idx)
                applied.append(_miss(item))
                continue

            rgb = _hex_to_rgb(item.color)
            matched_full = ""
            for hit in hits:
                line_rect, line_text = _expand_to_line(hit, line_index[page_idx])
                # Pad horizontally a touch so the highlight doesn't crowd the text.
                pad = 2.0
                target = fitz.Rect(
                    max(line_rect.x0 - pad, 0),
                    line_rect.y0,
                    min(line_rect.x1 + pad, page.rect.width),
                    line_rect.y1,
                )
                annot = page.add_highlight_annot(target)
                annot.set_colors(stroke=rgb)
                annot.set_opacity(0.4)
                annot.update()
                if not matched_full:
                    matched_full = line_text

            applied.append(
                AppliedHighlight(
                    page=page_idx,
                    line_text=item.line_text,
                    color=item.color,
                    reason=item.reason,
                    applied=True,
                    matched_text=matched_full,
                )
            )

        doc.save(out_path, garbage=4, deflate=True)
    finally:
        doc.close()

    successes = sum(1 for a in applied if a.applied)
    log.info("Applied %s/%s plan items to %s", successes, len(plan), out_path)
    return applied


def _hex_to_rgb(h: str) -> tuple[float, float, float]:
    h = (h or "").lstrip("#")
    if len(h) != 6:
        return hex_to_rgb("#FFEB3B")  # fall back to yellow on bad hex
    return hex_to_rgb("#" + h)


def _miss(item: "HighlightPlan") -> AppliedHighlight:
    return AppliedHighlight(
        page=item.page,
        line_text=item.line_text,
        color=item.color,
        reason=item.reason,
        applied=False,
        matched_text="",
    )


def _index_lines(page: fitz.Page) -> list[dict]:
    """Return [{bbox: fitz.Rect, text: str}, ...] for every text line on the page."""
    lines: list[dict] = []
    info = page.get_text("dict")
    for block in info.get("blocks", []):
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            bbox = fitz.Rect(*line["bbox"])
            text = " ".join(span.get("text", "") for span in line.get("spans", []))
            if text.strip():
                lines.append({"bbox": bbox, "text": text})
    return lines


def _expand_to_line(hit: fitz.Rect, lines: list[dict]) -> tuple[fitz.Rect, str]:
    """Given a hit bbox, return the full *row* bbox spanning every text segment
    on the same horizontal band as the hit.

    Heat-sheet rows like

        21    Henry Palmquist          12    EVER          NP    ____

    are seen by PyMuPDF as three separate "lines" because of the large
    horizontal gaps. We want a single continuous highlight covering the
    entire row including those gaps, so we union the bboxes of every
    segment whose y-band overlaps the hit's y-band into one rect
    spanning min(x0) → max(x1).
    """
    if not lines:
        return hit, ""
    matching = [e for e in lines if _y_overlap_fraction(hit, e["bbox"]) >= 0.5]
    if not matching:
        return hit, ""
    x0 = min(e["bbox"].x0 for e in matching)
    y0 = min(e["bbox"].y0 for e in matching)
    x1 = max(e["bbox"].x1 for e in matching)
    y1 = max(e["bbox"].y1 for e in matching)
    # Sort by x so the joined text reads left-to-right.
    matching_sorted = sorted(matching, key=lambda e: e["bbox"].x0)
    text = "   ".join(e["text"] for e in matching_sorted)
    return fitz.Rect(x0, y0, x1, y1), text


def _y_overlap_fraction(a: fitz.Rect, b: fitz.Rect) -> float:
    """Fraction of `a`'s vertical extent that overlaps `b`.

    Used to decide whether two text segments belong to the same row. We
    measure against `a` (the search hit) so a tall block-bbox doesn't
    erroneously catch the hit when only a thin sliver overlaps.
    """
    overlap = max(0.0, min(a.y1, b.y1) - max(a.y0, b.y0))
    height = a.y1 - a.y0
    return overlap / height if height > 0 else 0.0
