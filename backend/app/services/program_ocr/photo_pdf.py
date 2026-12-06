"""Photos of a meet program -> searchable PDF: the (straightened) photo with an invisible text layer.

The PDF then goes through the same smart-find and highlighting as any uploaded PDF, so photos get
every format the PDF engine already handles. No AI model is involved: Cloud Vision reads the words,
and the rules below place them.

Steps per page:
1. Give each word a column, from anchor words ("Heat", "Lane", "Event", "#N") that start every
   column (tolerates keystone), else from empty vertical strips; then group words into printed
   rows and fields.
2. Level the page (median word angle) and, when columns lean (a sheet photographed at an angle),
   warp so every column's left edge is vertical.
3. Across all pages, repair names the OCR slipped on, using the program's own most common spelling.
4. Write the photo as the page image and each printed row, one column at a time, as invisible text,
   the way Meet Manager's own PDFs are built, so the PDF engine finds the same columns and rows.

A "segment" below is a list: [line_no, x0, y0, x1, y1, text, column] in image pixels.
"""
from __future__ import annotations

import io
import math
import re
from collections import Counter, defaultdict

import fitz
from PIL import Image

from . import parse

WIDE = 1.2  # a gap wider than this many letter heights separates printed fields
PAGE_WIDTH_PT = 612.0


def segments(res: dict, W: int, Hh: int):
    """Runs of words as printed, levelled. Returns (angle, segments, letter height, column count)."""
    words = parse.load_words(res)
    if not words:
        return 0.0, [], 10.0, 1
    longw = [w for w in words if w.w > 2.5 * w.h]
    angs = sorted(math.atan2(w.uy, w.ux) for w in longw) or [0.0]
    ang = angs[len(angs) // 2]
    c, s = math.cos(-ang), math.sin(-ang)

    def level(x, y):
        return (W / 2 + (x - W / 2) * c - (y - Hh / 2) * s,
                Hh / 2 + (x - W / 2) * s + (y - Hh / 2) * c)

    lines, H = parse.build_lines(words)
    edges = anchor_columns(words, H, lines)
    if edges:
        ncols = len(edges)

        def col_at(x, y):
            return max([0] + [k for k in range(1, ncols) if x >= edges[k][0] + edges[k][1] * y - 0.5 * H])
    else:
        # Fallback for pages with few anchors (psych sheets, results): straight empty strips
        # between columns, measured on the levelled page.
        boxes = []
        for w in words:
            x, y = level(w.cx, w.cy)
            boxes.append([0, x - w.w / 2, y - w.h / 2, x + w.w / 2, y + w.h / 2, w.text, 0])
        cuts = _column_cuts(boxes, W, Hh, H)
        ncols = len(cuts) + 1

        def col_at(x, y):
            lx, _ = level(x, y)
            return sum(1 for g in cuts if lx > g)

    # Printed rows: the OCR's lines split by column. A tilted photo can leave a piece of a row
    # (the "-" in "5A-CHAT", the ":29.35" of a time) as its own OCR line, so pieces at the same
    # height in the same column are merged, and each row is rebuilt from its words left to right.
    groups: dict[tuple[int, int], list] = defaultdict(list)
    for li, line in enumerate(lines):
        for i in line:
            w = words[i]
            if abs(w.uy) > 0.9:  # a sideways reading (see parse._split_sideways_nt)
                continue
            col = col_at(w.cx - w.w / 2, w.cy)
            x, y = level(w.cx, w.cy)
            groups[(col, li)].append((x - w.w / 2, y - w.h / 2, x + w.w / 2, y + w.h / 2, w.text))

    def ymid(ws):
        return sorted((b[1] + b[3]) / 2 for b in ws)[len(ws) // 2]

    rows: list[tuple[int, int, list]] = []  # (column, row id, words)
    for (col, li), ws in sorted(groups.items(), key=lambda kv: (kv[0][0], ymid(kv[1]))):
        host = next((r for r in reversed(rows) if r[0] == col and abs(ymid(r[2]) - ymid(ws)) < 0.5 * H), None)
        if host is not None:
            host[2].extend(ws)
        else:
            rows.append((col, li, list(ws)))

    out = []
    for col, li, ws in rows:
        cur, prev = None, None
        for box in sorted(ws, key=lambda b: b[0]):
            text = box[4]
            gap = box[0] - cur[3] if cur else None
            if cur and gap < WIDE * H:
                tight = gap < 0.3 * H and (text in ",.:)-" or prev in ":(-"
                                           or (gap < 0.1 * H and not prev.endswith(",")
                                               # "Preston W": a middle initial stays its own word
                                               and not (len(text) == 1 and text.isupper()
                                                        and prev[-1:].islower())))
                # "2 : 29.35" and "5A - CHAT" on a tilted photo: still one token
                if gap < 0.8 * H and ((prev.endswith(":") and text[:1].isdigit())
                                      or (prev.endswith("-") and text[:1].isalnum())
                                      or (text == "-" and prev[-1:].isalnum() and gap < 0.35 * H)):
                    tight = True
                cur[5] += ("" if tight else " ") + text
                cur[3] = max(cur[3], box[2])
                cur[2] = min(cur[2], box[1])
                cur[4] = max(cur[4], box[3])
            else:
                if cur:
                    out.append(cur)
                cur = [li, box[0], box[1], box[2], box[3], text, col]
            prev = text
        if cur:
            out.append(cur)
    for sg in out:
        # OCR often reads the comma in "Last, First" as a period.
        sg[5] = re.sub(r"\b([A-Z][A-Za-z'\-]{2,})\. ([A-Z][a-z])", r"\1, \2", sg[5])
        # A dash belongs to the word before it only when a word follows ("GOAL-MW"); a dash
        # ending a word ("Luthra, Ari -") is a separate printed mark.
        sg[5] = re.sub(r"(?<=[A-Za-z])-(?=\s|$)", " -", sg[5])
        # "Kim , Dylan": no space before a comma.
        sg[5] = re.sub(r"(?<=[A-Za-z]) +,", ",", sg[5])
        # A first name starting with lowercase "l" is a capital I misread ("lan" for Ian).
        sg[5] = re.sub(r"(?<=, )l(?=[a-z])", "I", sg[5])
        # Relay legs lose small spaces: "Camila(8)", "3)Franklin", "Bridgens.Vivian".
        sg[5] = re.sub(r"(?<=[A-Za-z])\((\d{1,2})\)", r" (\1)", sg[5])
        sg[5] = re.sub(r"(?<![\d:.])([1-8]\))(?=[A-Z])", r"\1 ", sg[5])
        sg[5] = re.sub(r"\b([A-Z][a-z'\-]{2,})\.([A-Z][a-z])", r"\1, \2", sg[5])
        # It also adds a stray period after an age or lane ("Bentley 4. VC").
        sg[5] = re.sub(r"(?<![\d:.])(\d{1,2})\.(?=\s|$)", r"\1", sg[5])
    return ang, out, H, ncols


_ANCHOR = re.compile(r"^(Heat|Lane|Event|Flight|#\d*)$")  # Vision often splits "#4" into "#", "4"


def anchor_columns(words, H, lines=None):
    """Column left edges from anchor words ("Heat", "Lane", "Event", "#12"), which start every
    column in every Meet Manager layout. Each edge is a line x = a + b*y, so a keystoned photo's
    leaning columns still work. Returns None unless at least two columns are clear."""
    if not words:
        return None
    W = max(w.cx + w.w / 2 for w in words)
    # An anchor starts its run of text: no word just before it on the row (rules out
    # "COMBINE EVENTS #39" notes and anything mid-row).
    starts = set(range(len(words)))
    for line in lines or []:
        for a, b in zip(line, line[1:]):
            wa, wb = words[a], words[b]
            if (wb.cx - wb.w / 2) - (wa.cx + wa.w / 2) < 1.2 * H:
                starts.discard(b)
    pts = sorted((w.cx - w.w / 2, w.cy) for i, w in enumerate(words)
                 if i in starts and _ANCHOR.match(w.text))
    if len(pts) < 4:
        return None
    clusters = [[pts[0]]]
    for pt in pts[1:]:
        if pt[0] - clusters[-1][-1][0] > 0.12 * W:
            clusters.append([pt])
        else:
            clusters[-1].append(pt)
    clusters = [c for c in clusters if len(c) >= 2]
    if len(clusters) < 2:
        return None
    edges = []
    for c in clusters:
        if len(c) >= 3 and max(y for _, y in c) - min(y for _, y in c) > 20 * H:
            a, b = _fit(c)
            for _ in range(2):  # anchors line up tightly; refit without the strays
                keep = [(x, y) for x, y in c if abs(x - (a + b * y)) < 0.8 * H]
                if len(keep) >= 3:
                    a, b = _fit(keep)
            if abs(b) > 0.08:  # implausible lean (over ~4.5 degrees): use a vertical edge
                a, b = min(x for x, _ in c), 0.0
        else:
            a, b = min(x for x, _ in c), 0.0
        edges.append((a, b))
    return edges


def _fit(pts):
    """Least-squares x = a + b*y."""
    n = len(pts)
    my = sum(y for x, y in pts) / n
    mx = sum(x for x, y in pts) / n
    vy = sum((y - my) ** 2 for x, y in pts) or 1.0
    b = sum((y - my) * (x - mx) for x, y in pts) / vy
    return mx - b * my, b


def column_edges(segs, ncols, Hh):
    """Each column's left edge as x = a + b*y, fitted to where its rows start. None if too few rows."""
    starts = {}
    for li, x0, y0, x1, y1, t, c in segs:
        if y0 > 0.12 * Hh:
            key = (c, li)
            if key not in starts or x0 < starts[key][0]:
                starts[key] = (x0, (y0 + y1) / 2)
    fits = []
    for c in range(ncols):
        pts = [v for (cc, _), v in starts.items() if cc == c]
        if len(pts) < 8:
            return None
        for _ in range(3):  # fit, then drop indented rows (centred notes, wrapped names)
            a, b = _fit(pts)
            res = sorted(x - (a + b * y) for x, y in pts)
            cut = res[int(0.6 * (len(res) - 1))] + 5
            keep = [(x, y) for x, y in pts if x - (a + b * y) < cut]
            pts = keep if len(keep) >= 6 else pts
        fits.append(_fit(pts))
    return fits


def straighten(img, fits, W, Hh):
    """Warp so every column's left edge is vertical: each leaning column strip becomes an upright
    rectangle. Returns the new image and a function mapping old (x, y) to new x."""
    ymid = Hh / 2
    T = [0.0] + [a + b * ymid for a, b in fits] + [float(W)]

    def edges(y):
        return [0.0] + [a + b * y for a, b in fits] + [float(W)]

    e0, e1 = edges(0), edges(Hh)
    mesh = []
    for k in range(len(T) - 1):
        box = (int(round(T[k])), 0, int(round(T[k + 1])), Hh)
        quad = (e0[k], 0, e1[k], Hh, e1[k + 1], Hh, e0[k + 1], 0)
        mesh.append((box, quad))
    out = img.transform((W, Hh), Image.MESH, mesh, resample=Image.BICUBIC, fillcolor="white")

    def fwd(x, y):
        e = edges(y)
        for k in range(len(e) - 1):
            if x < e[k + 1] or k == len(e) - 2:
                span = (e[k + 1] - e[k]) or 1.0
                return T[k] + (x - e[k]) * (T[k + 1] - T[k]) / span
        return x

    return out, fwd


def gutters(segs, W, Hh, H):
    """x positions of empty vertical strips between columns, ignoring the page header band."""
    cover = [0] * (int(W) + 2)
    for _, x0, y0, x1, y1, t, _c in segs:
        if y0 > 0.12 * Hh:
            for x in range(max(0, int(x0)), min(len(cover), int(x1) + 1)):
                cover[x] += 1
    cuts, start = [], None
    for x in range(int(0.15 * W), int(0.85 * W)):
        if cover[x] == 0 and start is None:
            start = x
        elif cover[x] and start is not None:
            if x - start > 1.5 * H:
                cuts.append((start + x) / 2)
            start = None
    return cuts


def _starts_rows(boxes, g, H) -> bool:
    """A real column gutter has rows starting right of it: the first word after it on a row is a
    rank or lane number and the next is "Last," (a gap inside a column is followed by an age,
    team or time instead)."""
    rows = defaultdict(list)
    for bx in boxes:
        rows[round((bx[2] + bx[4]) / 2 / H)].append(bx)
    n = 0
    for ws in rows.values():
        right = sorted((bx for bx in ws if bx[1] >= g), key=lambda bx: bx[1])
        comma = len(right) >= 2 and (right[1][5].endswith(",") or (len(right) > 2 and right[2][5] == ","))
        if comma and right[0][5].isdigit() and len(right[0][5]) <= 3 and right[0][1] - g < 8 * H:
            n += 1
            if n >= 3:
                return True
    return False


def _column_cuts(boxes, W, Hh, H):
    """Gutters that start rows, with pieces of one gutter (no words between them) merged."""
    cuts = []
    for g in gutters(boxes, W, Hh, H):
        if not _starts_rows(boxes, g, H):
            continue
        if cuts and not any(cuts[-1] < bx[1] < g for bx in boxes if bx[2] > 0.12 * Hh):
            cuts[-1] = g  # same gutter, keep the piece nearest the column it starts
        else:
            cuts.append(g)
    return cuts


# Letters Cloud Vision swaps on photos, mapped to one shared form for comparison.
_CONFUSE = str.maketrans({"v": "y", "]": "J", "[": "J", "|": "l", "I": "l", "1": "l", "0": "O", "5": "S"})
_NAME = re.compile(r"(?<![A-Za-z])([A-Za-z\]\[|][A-Za-z'\-\]\[|]*, [A-Z\]\[|][A-Za-z'\-\]\[|]*"
                   r"(?: [A-Z\]\[|])?)(?=\s|$)")
_AGE = re.compile(r"\s*(\d{1,2})(?=\s|$)")


def _names_with_age(row):
    """(segment, match, age) for each 'Last, First [M]' in a printed row, age read from just after it."""
    row = sorted(row, key=lambda sg: sg[1])
    out = []
    for i, sg in enumerate(row):
        for m in _NAME.finditer(sg[5]):
            rest = sg[5][m.end():]
            if not rest.strip() and i + 1 < len(row):
                rest = row[i + 1][5]
            a = _AGE.match(rest)
            if a:
                out.append((sg, m, a.group(1)))
    return out


def repair_names(pages_segs) -> dict:
    """Use the program's own spelling of a name when one copy is an OCR slip (y read as v, J as ])
    or was cut off at the photo's edge. Only same-age copies are compared, and only a spelling seen
    more often wins, so two real swimmers with similar names are left alone."""
    rows = []
    for segs in pages_segs:
        by_line = defaultdict(list)
        for sg in segs:
            by_line[sg[0]].append(sg)
        rows.extend(by_line.values())
    seen = Counter()
    for row in rows:
        for sg, m, age in _names_with_age(row):
            seen[(m.group(1), age)] += 1
    fix = {}
    for (nm, age), n in seen.items():
        cands = []
        for (other, age2), n2 in seen.items():
            if age2 != age or other == nm or n2 <= n:
                continue
            same_letters = len(other) == len(nm) and other.translate(_CONFUSE) == nm.translate(_CONFUSE)
            cut_off = other.endswith(nm) and len(other) - len(nm) <= 2 and nm[0].islower()
            if same_letters or cut_off:
                cands.append(other)
        if len(cands) == 1:
            fix[(nm, age)] = cands[0]
    for row in rows:
        for sg, m, age in sorted(_names_with_age(row), key=lambda t: -t[1].start()):
            if (m.group(1), age) in fix:
                sg[5] = sg[5][:m.start(1)] + fix[(m.group(1), age)] + sg[5][m.end(1):]
    return fix


def _write_rows(page, segs, ncols, W, Hh, H, k, font):
    rows = defaultdict(list)  # columns were decided in segments()
    for sg in segs:
        rows[(sg[6], sg[0])].append(sg)
    # Where each column starts. Some layouts (SwimTopia) let a column's times run past where the
    # next column starts; the PDF engine finds columns from gaps, so keep each row's text left of
    # the next column.
    lefts = {}
    for c in {sg[6] for sg in segs}:
        xs = sorted(sg[1] for sg in segs if sg[6] == c)
        lefts[c] = xs[len(xs) // 20]
    order = sorted(rows, key=lambda key: (key[0], sum(s[2] for s in rows[key]) / len(rows[key])))
    for key in order:  # one printed row at a time, one column at a time
        row = sorted(rows[key], key=lambda s: s[1])
        x0 = row[0][1]
        hpx = sorted(s[4] - s[2] for s in row)[len(row) // 2]
        if hpx <= 0:
            continue
        sp = font.text_length(" ", fontsize=hpx)
        x1 = max(s[3] for s in row)
        nxt = lefts.get(key[0] + 1)
        if nxt is not None and x1 > nxt - 0.5 * H > x0 + 2 * H:
            x1 = nxt - 0.5 * H
        text = row[0][5]
        for b in row[1:]:  # pad gaps with spaces so each field lands near its printed x
            cur_w = font.text_length(text, fontsize=hpx)
            text += " " * max(1, round((b[1] - x0 - cur_w) / sp)) + b[5]
        w, h = (x1 - x0) * k, hpx * k
        fs = max(h, 1.0)
        tw = font.text_length(text, fontsize=fs) or 1
        ymed = sorted(s[4] for s in row)[len(row) // 2]
        left, base = x0 * k, ymed * k - 0.2 * h
        page.insert_text((left, base), text, fontsize=fs, fontname="helv", render_mode=3,
                         morph=(fitz.Point(left, base), fitz.Matrix(w / tw, 1)))


def build_pdf(jpegs: list[bytes], results: list[dict]) -> tuple[bytes, dict]:
    """Page images (JPEG) and their Cloud Vision responses -> (searchable PDF bytes, name repairs)."""
    prepared = []
    for jpg, res in zip(jpegs, results):
        img = Image.open(io.BytesIO(jpg)).convert("RGB")
        W, Hh = img.size
        ang, segs, H, ncols = segments(res, W, Hh)
        img = img.rotate(math.degrees(ang), resample=Image.BICUBIC, fillcolor="white")
        fits = column_edges(segs, ncols, Hh) if ncols > 1 else None
        if fits and max(abs(b) for a, b in fits) * Hh > 0.2 * H:  # visibly leaning columns
            img, fwd = straighten(img, fits, W, Hh)
            for sg in segs:
                width = sg[3] - sg[1]
                sg[1] = fwd(sg[1], (sg[2] + sg[4]) / 2)
                sg[3] = sg[1] + width
        prepared.append((img, W, Hh, segs, H, ncols))
    repairs = repair_names([p[3] for p in prepared])

    doc = fitz.open()
    font = fitz.Font("helv")
    for img, W, Hh, segs, H, ncols in prepared:
        k = PAGE_WIDTH_PT / W
        page = doc.new_page(width=W * k, height=Hh * k)
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=85)
        page.insert_image(page.rect, stream=buf.getvalue())
        _write_rows(page, segs, ncols, W, Hh, H, k, font)
    return doc.tobytes(garbage=3, deflate=True), repairs
