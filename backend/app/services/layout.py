"""Turn a PDF page into columns and rows of positioned words.

This is the geometry layer of the v1 "smart find, then highlight" pipeline.
It deliberately knows almost nothing about meet-program formats:

1. Read every word with its bounding box (PyMuPDF ``get_text("words")``).
2. Find the page's text columns. HY-TEK (Crystal Reports and Print-to-PDF)
   and SwimTopia both emit text blocks that never cross a column gutter, so
   the union of narrow block x-ranges gives the column edges. Wide blocks
   (page headers) are ignored for this.
3. Inside each column, group words into lines by vertical position.

Everything downstream (name matching, relay handling, highlighting) works on
``Line`` objects, so a format we've never seen still works as long as its
rows are horizontal runs of words — which is true of every meet program.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import fitz  # PyMuPDF

# Glyph substitutions seen in real programs (Print-to-PDF breaks ligatures).
_GLYPH_FIXES = {
    "ϐ": "fl",  # ϐ — "Butterϐly"
    "ﬁ": "fi",
    "ﬂ": "fl",
    "ﬀ": "ff",
    "ﬃ": "ffi",
    "ﬄ": "ffl",
    "’": "'",
    "‘": "'",
}

# A page with fewer words than this (but some images) is treated as a scan.
_SCAN_WORD_THRESHOLD = 15
# Blocks wider than this fraction of the page are headers, not column content.
_WIDE_BLOCK_FRACTION = 0.6


def fix_glyphs(text: str) -> str:
    for bad, good in _GLYPH_FIXES.items():
        text = text.replace(bad, good)
    return text


def normalize(text: str) -> str:
    """Lowercase, strip accents and punctuation (except hyphens) for matching."""
    text = fix_glyphs(text)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.casefold().replace("'", "")
    return re.sub(r"[^\w\-]", "", text)


@dataclass(slots=True)
class Word:
    x0: float
    y0: float
    x1: float
    y1: float
    text: str
    norm: str

    @property
    def yc(self) -> float:
        return (self.y0 + self.y1) / 2


@dataclass(slots=True)
class Line:
    page: int  # 0-indexed
    column: int
    col_x0: float
    col_x1: float
    words: list[Word]
    content_top: float = 0.0  # y where the page body starts (set by finder)
    is_record: bool = False  # continuation of a record-holder block (set by finder)

    @property
    def y0(self) -> float:
        return min(w.y0 for w in self.words)

    @property
    def y1(self) -> float:
        return max(w.y1 for w in self.words)

    @property
    def text(self) -> str:
        return " ".join(fix_glyphs(w.text) for w in self.words)


@dataclass(slots=True)
class PageLayout:
    page: int
    width: float
    height: float
    columns: list[tuple[float, float]]
    lines: list[Line] = field(default_factory=list)  # reading order
    word_count: int = 0
    is_scan: bool = False


def _merge_intervals(intervals: list[tuple[float, float]]) -> list[tuple[float, float]]:
    merged: list[list[float]] = []
    for x0, x1 in sorted(intervals):
        if merged and x0 <= merged[-1][1] + 1.0:
            merged[-1][1] = max(merged[-1][1], x1)
        else:
            merged.append([x0, x1])
    return [(a, b) for a, b in merged]


def _detect_columns(page: fitz.Page, words: list[Word]) -> list[tuple[float, float]]:
    width = page.rect.width
    blocks = [b for b in page.get_text("blocks") if b[4].strip()]
    # Ignore the page-header band (meet name, report title are often centered
    # and would bridge the gutter) and wide blocks.
    header_cut = page.rect.height * 0.11
    narrow = [
        b for b in blocks
        if (b[2] - b[0]) < width * _WIDE_BLOCK_FRACTION and b[3] > header_cut
    ]
    if not narrow:
        return [(0.0, width)]
    # Weighted coverage vote: each block votes for its x-range with its word
    # count, so a small centered title block can't bridge a column gutter.
    n = int(width) + 2
    cover = [0.0] * n
    for b in narrow:
        weight = len(b[4].split())
        for x in range(max(0, int(b[0])), min(n, int(b[2]) + 1)):
            cover[x] += weight
    peak = max(cover) or 1.0
    runs: list[tuple[float, float]] = []
    start = None
    for x, c in enumerate(cover):
        if c > peak * 0.06 and start is None:
            start = x
        elif c <= peak * 0.06 and start is not None:
            runs.append((float(start), float(x)))
            start = None
    if start is not None:
        runs.append((float(start), float(n)))
    cols = _merge_intervals(runs)
    # Drop slivers that hold almost no words (stray page numbers, logos).
    counts = [sum(1 for w in words if a - 1 <= (w.x0 + w.x1) / 2 <= b + 1) for a, b in cols]
    total = max(1, sum(counts))
    cols = [c for c, n in zip(cols, counts) if n / total >= 0.03] or [(0.0, width)]
    # If most of the body text lives in wide blocks, this is a 1-column page.
    wide_words = sum(
        len(b[4].split()) for b in blocks if (b[2] - b[0]) >= width * _WIDE_BLOCK_FRACTION
    )
    if wide_words > 0.5 * max(1, len(words)):
        return [(0.0, width)]
    return cols


def _column_for(cols: list[tuple[float, float]], w: Word) -> int:
    xc = (w.x0 + w.x1) / 2
    for i, (a, b) in enumerate(cols):
        if a - 1 <= xc <= b + 1:
            return i
    # Outside every column: nearest one.
    return min(range(len(cols)), key=lambda i: min(abs(xc - cols[i][0]), abs(xc - cols[i][1])))


def _group_lines(words: list[Word]) -> list[list[Word]]:
    lines: list[list[Word]] = []
    for w in sorted(words, key=lambda w: (w.yc, w.x0)):
        if lines:
            cur = lines[-1]
            ref = sum(x.yc for x in cur) / len(cur)
            height = max(1.0, min(w.y1 - w.y0, cur[0].y1 - cur[0].y0))
            if abs(w.yc - ref) <= height * 0.45:
                cur.append(w)
                continue
        lines.append([w])
    return [sorted(line, key=lambda w: w.x0) for line in lines]


_GLUED_AGE_LEG = re.compile(r"^(\d{1,2})(\d\))$")  # "128)" = age 12 + leg "8)"


def _split_glued(words: list[Word]) -> list[Word]:
    out: list[Word] = []
    for w in words:
        m = _GLUED_AGE_LEG.match(w.text)
        if m:
            a, b = m.group(1), m.group(2)
            cut = w.x0 + (w.x1 - w.x0) * len(a) / len(w.text)
            out.append(Word(w.x0, w.y0, cut, w.y1, a, a))
            out.append(Word(cut, w.y0, w.x1, w.y1, b, normalize(b)))
        else:
            out.append(w)
    return out


def _is_continuation(prev: list[Word], cur: list[Word]) -> bool:
    """A wrapped name fragment, e.g. SwimTopia's "Barrientos-Guijon," / "Isabel EXH"."""
    if not prev or not cur or len(cur) > 3:
        return False
    height = prev[0].y1 - prev[0].y0
    if cur[0].y0 - max(w.y1 for w in prev) > height * 0.6:
        return False
    if cur[0].x0 < prev[0].x0 + 5:  # not indented past the lane/place column
        return False
    if any(any(ch.isdigit() for ch in w.text) for w in cur):
        return False
    if cur[0].text.lower() in {"heat", "event", "flight"} or cur[0].text.startswith("#"):
        return False
    # The previous row must end its name portion with a dangling "Last," token.
    return any(w.text.endswith(",") for w in prev)


def _merge_continuations(lines: list[list[Word]]) -> list[list[Word]]:
    out: list[list[Word]] = []
    for line in lines:
        if out and _is_continuation(out[-1], line):
            prev = out[-1]
            # Insert the fragment right after the dangling "Last," token.
            idx = max(i for i, w in enumerate(prev) if w.text.endswith(",")) + 1
            out[-1] = prev[:idx] + line + prev[idx:]
        else:
            out.append(line)
    return out


def analyze_page(page: fitz.Page, page_index: int) -> PageLayout:
    raw = page.get_text("words")
    words = [Word(r[0], r[1], r[2], r[3], r[4], normalize(r[4])) for r in raw if r[4].strip()]
    words = _split_glued(words)
    layout = PageLayout(
        page=page_index,
        width=page.rect.width,
        height=page.rect.height,
        columns=[],
        word_count=len(words),
    )
    if len(words) < _SCAN_WORD_THRESHOLD and page.get_images():
        layout.is_scan = True
    if not words:
        return layout

    cols = _detect_columns(page, words)
    layout.columns = cols
    buckets: dict[int, list[Word]] = {i: [] for i in range(len(cols))}
    for w in words:
        buckets[_column_for(cols, w)].append(w)
    # Tighten each column to the words it actually holds.
    cols = [
        (min(w.x0 for w in buckets[i]), max(w.x1 for w in buckets[i])) if buckets[i] else cols[i]
        for i in range(len(cols))
    ]
    layout.columns = cols
    for ci in range(len(cols)):
        for lw in _merge_continuations(_group_lines(buckets[ci])):
            layout.lines.append(
                Line(page_index, ci, cols[ci][0], cols[ci][1], lw)
            )
    return layout


def analyze_pdf(path: str | Path) -> list[PageLayout]:
    with fitz.open(path) as doc:
        return [analyze_page(p, i) for i, p in enumerate(doc)]
