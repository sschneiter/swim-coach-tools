"""Draw colored highlights onto a meet program PDF.

Highlights are added as Highlight annotations (multiply blend, so text stays
crisp black on top of the color) and then *baked* into the page content.
Baking matters for printing: many viewers and printers drop annotations,
but baked content always prints.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import fitz


def hex_to_rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    if len(h) != 6:
        raise ValueError(f"Expected #RRGGBB, got {h!r}")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


@dataclass(slots=True)
class Paint:
    page: int
    x0: float
    y0: float
    x1: float
    y1: float
    color: str
    priority: int  # higher wins when two paints cover the same row


def resolve_overlaps(paints: list[Paint]) -> list[Paint]:
    """Where a swimmer paint and a team paint cover the same row, keep the swimmer's."""
    kept: list[Paint] = []
    for p in sorted(paints, key=lambda p: -p.priority):
        clash = False
        for k in kept:
            if k.page != p.page:
                continue
            ov_y = min(k.y1, p.y1) - max(k.y0, p.y0)
            ov_x = min(k.x1, p.x1) - max(k.x0, p.x0)
            h = min(k.y1 - k.y0, p.y1 - p.y0)
            w = min(k.x1 - k.x0, p.x1 - p.x0)
            if ov_y > 0.6 * h and ov_x > 0.6 * w and k.priority > p.priority:
                clash = True
                break
            if ov_y > 0.6 * h and ov_x > 0.9 * w and k.priority == p.priority:
                clash = True  # exact duplicate
                break
        if not clash:
            kept.append(p)
    return kept


def verify_unchanged(src: str | Path, dst: str | Path) -> list[str]:
    """Differences between the original and the highlighted copy, other than the color.

    Highlighting must never change the program: same pages, same size, same text.
    """
    problems: list[str] = []
    with fitz.open(src) as a, fitz.open(dst) as b:
        if len(a) != len(b):
            return [f"page count changed from {len(a)} to {len(b)}"]
        for i, (pa, pb) in enumerate(zip(a, b), 1):
            if pa.rect != pb.rect:
                problems.append(f"page {i} size changed")
            if pa.get_text("text") != pb.get_text("text"):
                problems.append(f"page {i} text changed")
            # Where images appear (saving can reorganize how they're stored, which is fine).
            place = lambda pg: sorted(tuple(round(v) for v in d["bbox"]) for d in pg.get_image_info())  # noqa: E731
            if place(pa) != place(pb):
                problems.append(f"page {i} images changed")
    return problems


def paint_pdf(src: str | Path, dst: str | Path, paints: list[Paint]) -> int:
    paints = resolve_overlaps(paints)
    with fitz.open(src) as doc:
        for p in paints:
            page = doc[p.page]
            rect = fitz.Rect(p.x0, p.y0, p.x1, p.y1) & page.rect
            annot = page.add_highlight_annot(rect)
            annot.set_colors(stroke=hex_to_rgb(p.color))
            annot.set_opacity(0.55)
            annot.update()
        doc.bake(annots=True, widgets=False)
        doc.save(dst, garbage=3, deflate=True)
    return len(paints)
