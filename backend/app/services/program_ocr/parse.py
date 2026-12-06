"""Turn Cloud Vision word boxes from meet program photos into a structured program.

Usage: python -m app.services.program_ocr.parse OUT.txt VISION1.json [VISION2.json ...]
Writes the line format render.py reads (E/R/H/L/T/M lines) and prints any
problems the checks found.
"""
import difflib
import json
import math
import re
import sys
from dataclasses import dataclass, field

TIME = r"(?:NT|NS|\d{1,2}:\d{2}\.\d{2}|\d{1,2}\.\d{2})"
TEAM = r"[A-Z]{2,6}-[A-Z]{2}"
# A school or club name as printed, e.g. "RV Girls-CO", "Farmers", "VALO". Words in it are
# single-spaced; the wide gap before the seed time is a tab (see line_text), so it stops there.
SCHOOL = r"[A-Za-z][A-Za-z0-9'&.\-]*(?: [A-Za-z0-9'&.\-]+){0,3}"
NAME = r"[A-Za-z][A-Za-z'\-]*(?: [A-Za-z][A-Za-z'\-]*)*[,.]\s?[A-Za-z][A-Za-z'\-\]\|/ ]*?"

QUAL = r"(?:\s+([A-Z][A-Z0-9]{1,4})(?![\w-]))?"  # time-standard tag after a seed, e.g. DIV1

PATTERNS = [
    ("cont", re.compile(r"(\d+)\s*(?:Finals|Prelims)?\s*\(\s*#\s?(\d+)\s+([^)]+?)\s*\)")),
    ("event", re.compile(
        r"(?:(Event|#)\s?(\d+)\s+)?([A-Za-z]*(?:irls|oys|omen|en|ixed))\s+"
        r"(?:(\d+\s?-\s?\d+|\d+\s?&\s?(?:Under|Over)|Open)\s+)?(\d+)\s+(?:(SC|LC)\s+)?(Yard|Meter)s?\s+"
        r"((?:Freestyle|Backstroke|Breaststroke|Butterfly|IM|Medley|Free)(?:\s+Relay)?)")),
    ("heat", re.compile(
        r"(?:[A-Za-z]*\s+)?(\d+)?\s*of\s+(\d+)\s+(Finals|Prelims|Timed Finals)"
        r"(?:\s+Starts\s+at(?:\s+(\d{1,2}\s?:\s?\d{2}\s?[AP]M))?)?")),
    ("colhead", re.compile(r"(?:Lane\s+)?(?:Name|Team)\s+(?:Age\s+(?:Team|School)|Relay)\s+Seed\s+Tim\w*")),
    ("time", re.compile(r"^\s*(\d{1,2}\s?:\s?\d{2}\s?[AP]M)\s*$")),
    ("relay", re.compile(rf"(?:(\d{{1,2}})\s+)?({TEAM})\s+([A-F])\s+({TIME})(?![\d:]){QUAL}")),
    ("row", re.compile(rf"(?:(\d{{1,2}})\s+)?({NAME})\s+(\d{{1,2}})\s+({TEAM})\s+({TIME})(?![\d:]){QUAL}")),
    ("row", re.compile(rf"(?:(\d{{1,2}})\s+)?({NAME})\t(?:(\d{{1,2}})\s+)?({SCHOOL})\t({TIME})(?![\d:]){QUAL}")),
    ("member", re.compile(rf"(?:([1-4])\)\s*)?({NAME})\s+(\d{{1,2}})\.?(?=\s|$|\x00)")),
    ("member", re.compile(r"(?:([1-4])\)\s*)?([A-Z][A-Za-z'\-]+[,.]\s?[A-Z][A-Za-z'\-]+(?: [A-Z])?)()\s*(?=$|\x00)")),
    ("standard", re.compile(r"(?<![\w:.])((?:\d{1,2}:)?\d{1,2}\.\d{2})\s+([A-Z][A-Z0-9]{1,4})(?![\w-])")),
]


@dataclass
class Word:
    text: str
    cx: float
    cy: float
    h: float
    w: float
    ux: float
    uy: float
    left: float
    right: float


def load_words(source):
    """Word boxes from a Cloud Vision response (a dict, or a path to its JSON)."""
    data = source if isinstance(source, dict) else json.load(open(source))
    words = []
    for a in data.get("textAnnotations", [])[1:]:
        v = [(p.get("x", 0), p.get("y", 0)) for p in a["boundingPoly"]["vertices"]]
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = v
        dx, dy = (x1 - x0 + x2 - x3) / 2, (y1 - y0 + y2 - y3) / 2
        n = math.hypot(dx, dy) or 1
        h = (math.hypot(x3 - x0, y3 - y0) + math.hypot(x2 - x1, y2 - y1)) / 2
        cx, cy = sum(p[0] for p in v) / 4, sum(p[1] for p in v) / 4
        words.append(Word(normalise(a["description"]), cx, cy, h, n, dx / n, dy / n, 0, 0))
    words = _split_sideways_nt(words)
    # Short words have unreliable angles: borrow the median angle of nearby long words.
    longw = [w for w in words if w.w > 2.5 * w.h]
    for w in words:
        near = sorted(longw, key=lambda o: (o.cx - w.cx) ** 2 + (o.cy - w.cy) ** 2)[:7]
        if near:
            angs = sorted(math.atan2(o.uy, o.ux) for o in near)
            a = angs[len(angs) // 2]
            w.ux, w.uy = math.cos(a), math.sin(a)
    return words


def _split_sideways_nt(words):
    """Cloud Vision sometimes also reads a stacked column of "NT" seed times sideways, as a
    rotated word like "NNNN" or "ZZZZ" (a sideways N looks like Z; the T is lost). Usually the
    real "NT" words are there too, so the sideways copy is dropped; a row with no "NT" of its
    own gets one back."""
    flat = [w for w in words if abs(w.ux) > 0.9]
    if len(flat) < 0.8 * len(words):
        return words  # the page itself is rotated; leave it alone
    sideways = [w for w in words if abs(w.uy) > 0.9 and re.fullmatch(r"[NZT]+", w.text)]
    out = [w for w in words if not any(w is x for x in sideways)]
    for w in sideways:
        k = len(w.text)
        top = w.cy - w.w / 2
        for i in range(k):
            cy = top + (i + 0.5) * w.w / k
            if not any(abs(o.cx - w.cx) < 1.5 * w.h and abs(o.cy - cy) < 0.6 * w.h
                       for o in flat):
                out.append(Word("NT", w.cx, cy, 0.7 * w.h, w.h, 1.0, 0.0, 0, 0))
    return out


def _link_score(cur, o, H):
    dx, dy = o.cx - cur.cx, o.cy - cur.cy
    par = dx * cur.ux + dy * cur.uy
    perp = abs(-dx * cur.uy + dy * cur.ux)
    gap = par - (cur.w + o.w) / 2
    tol = 0.95 if (o.text in ",." or cur.text in ",.") else 0.6
    if par <= 0 or gap > 16 * H or perp > tol * H:
        return None
    if o.text in ",.:" and gap > 2 * H:
        return None  # punctuation sticks to the word before it; never link to it across a gap
    if o.text in ",.:" and gap < 0.5 * H:
        return 0.0  # ...and always to a word right next to it, e.g. the "1" in "1 : 49.91"
    return max(gap, 0) + 8 * perp


def build_lines(words):
    """Link each word to its right neighbour when both pick each other as best."""
    hs = sorted(w.h for w in words)
    H = hs[len(hs) // 2]
    n = len(words)
    right, left = [None] * n, [None] * n
    rs, ls = [1e18] * n, [1e18] * n
    for i in range(n):
        a = words[i]
        for j in range(n):
            if i == j:
                continue
            b = words[j]
            if abs(b.cy - a.cy) > 3 * H or b.cx <= a.cx:
                continue
            sc = _link_score(a, b, H)
            if sc is None:
                continue
            if sc < rs[i]:
                rs[i], right[i] = sc, j
            if sc < ls[j]:
                ls[j], left[j] = sc, i
    nxt = {i: right[i] for i in range(n) if right[i] is not None and left[right[i]] == i}
    has_prev = set(nxt.values())
    lines = []
    for i in range(n):
        if i in has_prev:
            continue
        line = [i]
        while line[-1] in nxt:
            line.append(nxt[line[-1]])
        lines.append(line)
    return join_after_comma(words, lines, H), H


def join_after_comma(words, lines, H):
    """A line that ends in a comma continues on the nearest line to its right."""
    for a in list(lines):
        if a not in lines or not words[a[-1]].text.endswith(","):
            continue
        end = words[a[-1]]
        best, bestd = None, None
        for b in lines:
            if b is a:
                continue
            st = words[b[0]]
            dx, dy = st.cx - end.cx, st.cy - end.cy
            par = dx * end.ux + dy * end.uy
            perp = abs(-dx * end.uy + dy * end.ux)
            if 0 < par < 4 * H and perp < 1.1 * H and (bestd is None or par < bestd):
                best, bestd = b, par
        if best is not None:
            a.extend(best)
            lines.remove(best)
    return lines


def normalise(s):
    """Undo common OCR slips: accents, an age stuck to an initial, stray dots."""
    import unicodedata
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    s = re.sub(r"\b([A-Z])(\d{1,2})\b", r"\1 \2", s)        # "X8" -> "X 8"
    s = re.sub(r"(?<=\s\d)(\d?)\.(?=\s|$)", r"\1", s)            # "14." -> "14"
    return s


# A gap wider than this many letter-heights separates printed columns (name | school | seed).
WIDE_GAP = 1.2


def line_text(words, line, H):
    """Join words, keeping a map from character offset to word index."""
    s, owners = "", []
    prev = None
    for idx in line:
        w = words[idx]
        if prev is not None:
            p = words[prev]
            dx, dy = w.cx - p.cx, w.cy - p.cy
            gap = dx * p.ux + dy * p.uy - (p.w + w.w) / 2
            tight = w.text in ",.:)-" or p.text in ":(-" or p.text.endswith(":")
            if not (tight and gap < 0.35 * H):
                s += "\t" if gap > WIDE_GAP * H else " "
                owners.append(idx)
        s += w.text
        owners.extend([idx] * len(w.text))
        prev = idx
    return s, owners


@dataclass
class Item:
    kind: str
    groups: tuple
    x: float
    y: float
    page: int
    col: int = 0
    text: str = ""
    line: int = 0
    wids: tuple = ()   # indexes of the OCR words this item was built from
    box: tuple = ()    # (x0, y0, x1, y1) on the page image, for review crops


def extract_items(words, lines, H, page):
    items = []
    for li, line in enumerate(lines):
        s, owners = line_text(words, line, H)
        taken = [False] * len(s)
        for kind, rx in PATTERNS:
            masked = "".join("\x00" if t else c for c, t in zip(s, taken))
            for m in rx.finditer(masked):
                if any(taken[m.start():m.end()]):
                    continue
                for k in range(m.start(), m.end()):
                    taken[k] = True
                w = words[owners[m.start()]]
                wids = _span_words(owners, m.start(), m.end())
                items.append(Item(kind, m.groups(), w.cx - w.w / 2 * w.ux, w.cy, page,
                                  text=m.group(0), line=page * 100000 + li,
                                  wids=wids, box=_box(words, wids)))
        # Keep leftovers so a human or Claude can review them.
        for m in re.finditer(r"[^\x00]+", "".join("\x00" if t else c for c, t in zip(s, taken))):
            rest = re.sub(r"\s+", " ", m.group(0)).strip()
            if len(rest) > 3 and re.search(r"[A-Za-z]{3}", rest):
                off = m.start() + (len(m.group(0)) - len(m.group(0).lstrip()))
                w = words[owners[min(off, len(owners) - 1)]]
                wids = _span_words(owners, m.start(), m.end())
                items.append(Item("other", (rest,), w.cx - w.w / 2 * w.ux, w.cy, page,
                                  text=rest, line=page * 100000 + li,
                                  wids=wids, box=_box(words, wids)))
    return items


def _span_words(owners, start, end):
    return tuple(sorted({owners[k] for k in range(start, min(end, len(owners)))}))


def _box(words, wids):
    if not wids:
        return ()
    ws = [words[i] for i in wids]
    return (min(w.cx - w.w / 2 for w in ws), min(w.cy - w.h / 2 for w in ws),
            max(w.cx + w.w / 2 for w in ws), max(w.cy + w.h / 2 for w in ws))


# Kinds that mean a word was understood as program content.
UNDERSTOOD = {"cont", "event", "heat", "colhead", "time", "relay", "row", "member", "standard",
              "note", "header"}


def page_coverage(items, n_words: int) -> float:
    """Share of a page's recognized words that ended up in program content."""
    used = {w for it in items if it.kind in UNDERSTOOD for w in it.wids}
    return len(used) / n_words if n_words else 1.0


def guess_columns(items, width):
    """Count columns from big horizontal gaps between where entries start."""
    xs = sorted(it.x for it in items if it.kind in ("row", "heat", "event", "relay"))
    if not xs:
        return 1
    return 1 + sum(1 for a, b in zip(xs, xs[1:]) if b - a > 0.15 * width)


def assign_columns(items, ncols, width):
    """Cluster item x positions into ncols columns (1-D k-means)."""
    if not ncols:
        ncols = guess_columns(items, width)
    xs = [it.x for it in items if it.kind in ("row", "heat", "event", "relay")]
    if ncols == 1:
        for it in items:
            it.col = 0
        return ncols
    cents = [width * (k + 0.5) / ncols for k in range(ncols)]
    for _ in range(20):
        groups = [[] for _ in cents]
        for x in xs:
            groups[min(range(ncols), key=lambda k: abs(x - cents[k]))].append(x)
        cents = [sum(g) / len(g) if g else c for g, c in zip(groups, cents)]
    # Each column's left edge: where its lanes, heats and titles start.
    edges = []
    for k in range(ncols):
        g = sorted(x for x in xs if min(range(ncols), key=lambda j: abs(x - cents[j])) == k)
        edges.append(g[len(g) // 20] if g else cents[k])
    for it in items:
        # An item belongs to the rightmost column whose left edge it starts after.
        it.col = max(k for k in range(ncols) if k == 0 or it.x > edges[k] - 0.03 * width)
    return ncols


@dataclass
class Heat:
    num: int
    of: int
    kind: str
    time: str
    rows: list = field(default_factory=list)
    item: object = None   # the heat's header line, for locating it on the page


@dataclass
class Event:
    num: int
    title: str
    relay: bool
    heats: list = field(default_factory=list)
    standards: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    prefix: str = ""
    item: object = None   # the event title line, for locating it on the page


def clean_name(n):
    n = n.strip().rstrip("/").strip()
    n = re.sub(r"^([^,.]+)\.\s?", r"\1, ", n, count=1)
    n = re.sub(r"\s[\]|]$", " J", n)
    n = re.sub(r",(?=\S)", ", ", n)
    # A stray letter before the surname is a misread lane digit ("B Banach, Eleanor G").
    n = re.sub(r"^[A-Za-z0-9]\s+(?=[A-Z][a-z][^,]*,)", "", n)
    return n


def clean_time(t):
    return re.sub(r"\s", "", t).replace("AM", " AM").replace("PM", " PM")


def build_program(items):
    items.sort(key=lambda it: (it.page, it.col, it.y))
    events, ev, heat, problems = [], None, None, []
    pending_time = ""
    for it in items:
        g = it.groups
        if it.kind == "event":
            prefix, num_s, gend, age, dist, course, unit, stroke = g
            num = int(num_s) if num_s else None
            gender = "Girls" if gend.endswith("irls") else "Boys" if gend.endswith("oys") else gend
            age = re.sub(r"\s*&\s*", " & ", re.sub(r"\s*-\s*", "-", age)) + " " if age else ""
            title = f"{gender} {age}{dist} {course + ' ' if course else ''}{unit} {stroke}"
            ev = Event(num, title, "Relay" in stroke, prefix=prefix or "", item=it)
            events.append(ev)
            heat = None
        elif it.kind == "cont":
            num = int(g[1])
            ev = next((e for e in events if e.num == num), None)
            if ev is None:
                ev = Event(num, g[2], "Relay" in g[2])
                events.append(ev)
            heat = Heat(int(g[0]), 0, "Finals", "", item=it)
            ev.heats.append(heat)
        elif it.kind == "heat":
            if ev is None:
                problems.append(f"heat with no event: {it.text}")
                continue
            num = int(g[0]) if g[0] else (ev.heats[-1].num + 1 if ev.heats else 1)
            if not g[0]:
                problems.append(f"#{ev.num} heat {num}: heat number inferred")
            heat = Heat(num, int(g[1]), g[2], clean_time(g[3]) if g[3] else pending_time, item=it)
            pending_time = ""
            ev.heats.append(heat)
        elif it.kind == "standard":
            # Time standards print under the event title, before the first heat.
            if ev is not None and not ev.heats:
                ev.standards.append((g[0], g[1]))
            elif heat is not None:
                heat.rows.append(it)
        elif it.kind == "time":
            # A start time that split off from its heat line.
            if heat is not None and not heat.time:
                heat.time = clean_time(g[0])
            else:
                pending_time = clean_time(g[0])  # may belong to the heat line just below
        elif it.kind in ("row", "relay", "member") and ev is not None and heat is None:
            # Entries with no heat line above them: the heat header was unreadable.
            heat = Heat(1, 0, "Finals", "")
            ev.heats.append(heat)
            problems.append(f"#{ev.num} heat header unreadable, assumed heat 1")
            heat.rows.append(it)
        elif it.kind == "other" and ev is not None and not ev.heats:
            if not re.fullmatch(r"(Lane|Name|Age|Team|Seed|Time|Relay|Heat|\s)+", it.text):
                it.kind = "note"  # kept: counts as understood text
                note = re.sub(r"\*\*\s+", "**", re.sub(r"#\s+", "#", it.text))
                ev.notes.append(re.sub(r"\s*/\s*", "/ ", note))  # e.g. "**COMBINED EVENT"
        elif it.kind in ("row", "relay", "member", "other") and heat is not None:
            if it.kind == "other" and re.fullmatch(r"(Heat|Lane|Name|Team|Seed Time|\s)+", it.text):
                continue
            heat.rows.append(it)
    # Fill in event numbers that were cut off, from their neighbours.
    for i, e in enumerate(events):
        if e.num is None:
            after = next((x.num - (j + 1) for j, x in enumerate(events[i + 1:]) if x.num), None)
            before = next((x.num + (j + 1) for j, x in enumerate(reversed(events[:i])) if x.num), None)
            e.num = after if after is not None else before
            problems.append(f"#{e.num} number inferred (title cut off in photo)")
    # Merge continuation heats into the right event and drop duplicates.
    merged = {}
    for e in events:
        if e.num is None:
            problems.append(f"dropped event with unknown number: {e.title}")
            continue
        if e.num in merged:
            merged[e.num].heats.extend(e.heats)
            merged[e.num].standards.extend(x for x in e.standards if x not in merged[e.num].standards)
        else:
            merged[e.num] = e
    return sorted(merged.values(), key=lambda e: e.num), problems


MAX_LANE = 6


def infer_max_lane(items):
    """Highest lane number that appears regularly (ignores stray misreads)."""
    from collections import Counter
    c = Counter(int(it.groups[0]) for it in items if it.kind in ("row", "relay")
                and it.groups[0] and it.groups[0].isdigit())
    total = sum(c.values()) or 1
    good = [ln for ln, k in c.items() if k >= 0.03 * total]
    return max(good) if good else 6


def seed_order(lanes):
    """Meet Manager centre seeding: fastest in the middle lane, then outwards."""
    c = lanes // 2
    order, step = [c], 1
    while len(order) < lanes:
        for ln in (c + step, c - step):
            if 1 <= ln <= lanes and len(order) < lanes:
                order.append(ln)
        step += 1
    return order


def fix_lanes(rows, problems, where):
    """Rows are printed in lane order, so repair missing or misread lanes."""
    n = len(rows)
    lanes = [int(r[1]) if (r[1] or "").isdigit() else None for r in rows]
    prev = 0
    for k, ln in enumerate(lanes):  # drop lanes that break the increasing order
        nxt = next((x for x in lanes[k + 1:] if x is not None), MAX_LANE + 1)
        if ln is not None and not (prev < ln <= MAX_LANE and ln < nxt + 1):
            lanes[k] = None
        if lanes[k] is not None:
            prev = lanes[k]
    if None not in lanes and lanes == [int(r[1]) if (r[1] or "").isdigit() else None for r in rows]:
        return
    if all(x is None for x in lanes):
        lanes = sorted(seed_order(MAX_LANE)[:n])
    else:
        for k in range(n):
            if lanes[k] is None:
                before = next((lanes[j] + (k - j) for j in range(k - 1, -1, -1) if lanes[j] is not None), None)
                after = next((lanes[j] - (j - k) for j in range(k + 1, n) if lanes[j] is not None), None)
                lanes[k] = before if before is not None else after
        if min(lanes) < 1 or max(lanes) > MAX_LANE or len(set(lanes)) < n:
            lanes = sorted(seed_order(MAX_LANE)[:n])
    for r, ln in zip(rows, lanes):
        r[1] = str(ln)
    problems.append(f"{where}: lane numbers repaired")


def seconds(t):
    if t in ("NT", "NS"):
        return 1e9
    if ":" in t:
        m, s = t.split(":")
        return int(m) * 60 + float(s)
    return float(t)


def match_member(name, age, full_names):
    """Relay lines are blurrier; snap a member name to the same swimmer's entry elsewhere."""
    pool = sorted({n for (a, _), ns in full_names.items() if a == age for n in ns})
    best = difflib.get_close_matches(name, pool, n=1, cutoff=0.82)
    return best[0] if best else name


def age_range(title):
    """(lowest, highest) age allowed by an event title, or None for Open."""
    m = re.search(r"\b(\d+)-(\d+)\b", title)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r"\b(\d+) & Under", title)
    if m:
        return 0, int(m.group(1))
    m = re.search(r"\b(\d+) & Over", title)
    if m:
        return int(m.group(1)), 99
    return None


def bad_age(age, ages):
    return bool(age) and ages is not None and not (ages[0] <= int(age) <= ages[1])


def _union(items):
    """(page, box) covering items on the page where most of them are."""
    its = [i for i in items if i is not None and getattr(i, "box", ())]
    if not its:
        return None
    pages = [i.page for i in its]
    page = max(set(pages), key=pages.count)
    boxes = [i.box for i in its if i.page == page]
    return page, (min(b[0] for b in boxes), min(b[1] for b in boxes),
                  max(b[2] for b in boxes), max(b[3] for b in boxes))


# Where each heat and event is on the page images, and its rebuilt lines, so a
# reviewer can compare the two side by side. Filled in by finish().
LOCATIONS: dict = {}


def finish(events, problems):
    """Build final rows, repair cut-off names and lanes, and run checks."""
    any_times = any(h.time for e in events for h in e.heats)
    prefixes = [e.prefix for e in events if e.prefix]
    style = max(set(prefixes), key=prefixes.count) if prefixes else "#"
    full_names = {}
    for e in events:
        for h in e.heats:
            for it in h.rows:
                if it.kind == "row" and it.groups[1][0].isupper():
                    full_names.setdefault((it.groups[2], it.groups[3]), set()).add(clean_name(it.groups[1]))
    out = []
    LOCATIONS.clear()
    for e in events:
        ev_start = len(out)
        ages = age_range(e.title)
        label_prefix = "Event " if e.prefix == "Event" or (not e.prefix and style == "Event") else "#"
        out.append(("R" if e.relay else "E", f"{label_prefix}{e.num} {e.title}"))
        for note in e.notes:
            out.append(("N", note))
        for t, tag in e.standards:
            out.append(("S", t, tag))
        # Every heat "N of M" from 1 to M should be present exactly once.
        of_m = max((x.of for x in e.heats), default=0)
        nums = [x.num for x in e.heats]
        missing = [n for n in range(1, of_m + 1) if n not in nums]
        if missing:
            problems.append(f"#{e.num}: heat {', '.join(map(str, missing))} of {of_m} is missing; "
                            f"part of a column or page may not have been read")
        dupes = sorted({n for n in nums if nums.count(n) > 1})
        if dupes:
            problems.append(f"#{e.num}: heat {', '.join(map(str, dupes))} appears more than once")
        for h in sorted(e.heats, key=lambda h: h.num):
            of = h.of or max((x.of for x in e.heats), default=0)
            label = f"Heat {h.num} of {of} {h.kind}"
            # A heat continued from the previous column ("Heat 5 Finals (#2 ...)") has no
            # start time in print, so only a heat with its own header is expected to have one.
            if not h.time and any_times and h.of:
                problems.append(f"#{e.num} heat {h.num}: start time missing")
            out.append(("H", label, f"Starts at {h.time}" if h.time else ""))
            heat_start = len(out) - 1
            rows = []
            line_y = {}
            for it in h.rows:
                line_y[it.line] = min(line_y.get(it.line, 1e9), it.y)
            key = (lambda r: r.y) if e.relay else (lambda r: (line_y[r.line], r.x))
            for it in sorted(h.rows, key=key):
                g = it.groups
                if it.kind == "row":
                    lane, name, age, team, seed, qual = g
                    age = age or ""  # high school programs often leave the age blank
                    if re.match(r"^\s*[A-Za-z0-9]\s+[A-Z][a-z][^,]*,", name):
                        lane = ""  # the lane digit was misread as a letter
                    name = clean_name(name)
                    known = full_names.get((age, team), set())
                    cut = [n for n in known if n.endswith(name) and n != name]
                    short = [n for n in known if n.startswith(name + " ")]
                    if len(cut) == 1:
                        name = cut[0]
                    elif len(short) == 1:
                        name = short[0]
                    elif not name[0].isupper():
                        problems.append(f"#{e.num} heat {h.num}: name cut off: {name}")
                    rows.append(["L", lane, name, age, team, seed, qual or ""])
                    if bad_age(age, ages):
                        problems.append(f"#{e.num} heat {h.num}: age {age} outside the event's ages for {name}")
                elif it.kind == "relay":
                    rows.append(["T", g[0], g[1], g[2], g[3], g[4] or ""])
                elif it.kind == "member" and e.relay:
                    leg, age = g[0], g[2]
                    nm = clean_name(g[1])
                    if not age:  # age cut off: take it from the same swimmer elsewhere
                        hits = [a for (a, _), ns in full_names.items()
                                for n in ns if difflib.SequenceMatcher(None, n, nm).ratio() > 0.85]
                        age = hits[0] if len(set(hits)) == 1 else ""
                        problems.append(f"#{e.num} heat {h.num}: age for {nm} " + (f"filled in as {age}" if age else "unknown"))
                    if (bad_age(age, ages) and len(age) == 2 and age[0] == "1"
                            and not re.search(r" [A-Z]$", nm) and not bad_age(age[1], ages)):
                        nm, age = nm + " I", age[1]  # "Tori I 9" read as "Tori 19"
                    if age and int(age) < 4:
                        problems.append(f"#{e.num} heat {h.num}: age {age} for {nm} is unreadable, left blank")
                        age = ""
                    elif bad_age(age, ages):
                        problems.append(f"#{e.num} heat {h.num}: {nm} is {age}, outside the relay's ages (swimming up?)")
                    nm = match_member(nm, age, full_names) if age else nm
                    rows.append(["m", (f"{leg}) " if leg else "") + f"{nm} {age}".strip(), it.x, it.y, leg])
                elif it.kind in ("other", "standard"):
                    problems.append(f"#{e.num} heat {h.num}: unread text: {it.text}")
            # Relay swimmers print two per line under their team: pair the left
            # and right columns top to bottom.
            final, block = [], []

            def flush():
                if not block:
                    return
                legs = [b[4] for b in block if b[4]]
                missing = [l for l in "1234" if l not in legs]
                if len(block) == 4 and len(legs) == 3 and len(missing) == 1:
                    for b in block:  # the one unnumbered leg must be the missing number
                        if not b[4]:
                            b[4] = missing[0]
                            b[1] = f"{missing[0]}) {b[1]}"
                if all(b[4] for b in block):  # numbered legs: 1) 3) left, 2) 4) right
                    lefts = sorted([b for b in block if b[4] in "13"], key=lambda b: b[4])
                    rights = sorted([b for b in block if b[4] in "24"], key=lambda b: b[4])
                else:
                    mid = (min(b[2] for b in block) + max(b[2] for b in block)) / 2
                    lefts = sorted([b for b in block if b[2] <= mid], key=lambda b: b[3])
                    rights = sorted([b for b in block if b[2] > mid], key=lambda b: b[3])
                for k in range(max(len(lefts), len(rights))):
                    final.append(["M", lefts[k][1] if k < len(lefts) else "",
                                  rights[k][1] if k < len(rights) else ""])
                if len(block) != 4:
                    problems.append(f"#{e.num} heat {h.num}: relay has {len(block)} swimmers listed")
                block.clear()

            for r in rows:
                if r[0] == "m":
                    block.append(r)
                else:
                    flush()
                    final.append(r)
            flush()
            lanes_rows = [r for r in final if r[0] in ("L", "T")]
            fix_lanes(lanes_rows, problems, f"#{e.num} heat {h.num}")
            if not lanes_rows:
                problems.append(f"#{e.num} heat {h.num}: no entries were read for this heat")
            elif len(lanes_rows) > MAX_LANE:
                problems.append(f"#{e.num} heat {h.num}: {len(lanes_rows)} entries for a {MAX_LANE}-lane pool; "
                                f"two heats or columns may have merged")
            lanes_used = [r[1] for r in lanes_rows]
            if len(set(lanes_used)) < len(lanes_used):
                problems.append(f"#{e.num} heat {h.num}: the same lane appears twice")
            # Seeding check: fastest seed should be in lane 3, then 4, 2, 5, 1, 6.
            seed_of = lambda r: r[5] if r[0] == "L" else r[4]  # noqa: E731
            timed = [r for r in lanes_rows if seed_of(r) not in ("NT", "NS")]
            if len(timed) >= 2:
                rank = {l: k for k, l in enumerate(seed_order(MAX_LANE))}
                sec = {int(r[1]): seconds(seed_of(r)) for r in timed}
                # A slower seed should never sit in a more central lane than a faster one.
                bad = any(sec[a] < sec[b] and rank[a] > rank[b] for a in sec for b in sec)
                if bad:
                    problems.append(f"#{e.num} heat {h.num}: unusual seeding, check lanes and times (or a combined event)")
            for r in final:
                out.append(tuple(r))
            LOCATIONS[(e.num, h.num)] = (_union([h.item, *h.rows]), out[heat_start:])
        first = e.heats[0] if e.heats else None
        LOCATIONS[(e.num, None)] = (
            _union([e.item, *(first.rows if first else []), first.item if first else None]),
            out[ev_start:ev_start + 12])
    # Event numbers should run without gaps. A gap is fine when those events belong to
    # another session, but it can also mean a column or page was missed.
    nums = sorted(e.num for e in events if e.num is not None)
    for a, b in zip(nums, nums[1:]):
        if b - a > 1:
            gap = f"#{a + 1}" if b - a == 2 else f"#{a + 1} to #{b - 1}"
            problems.append(f"Events {gap} are not in this program. That's fine if they're in "
                            f"another session; otherwise a column or page may be missing")
    return out


def main():
    out_path, paths = sys.argv[1], sys.argv[2:]
    items = []
    for page, p in enumerate(paths, 1):
        words = load_words(p)
        lines, H = build_lines(words)
        its = extract_items(words, lines, H, page)
        width = max(w.cx for w in words)
        assign_columns(its, None, width)
        items.extend(its)
    events, problems = build_program(items)
    rows = finish(events, problems)
    with open(out_path, "w") as f:
        for r in rows:
            f.write("|".join(str(x) for x in r) + "\n")
    print(f"{len(events)} events, {sum(1 for r in rows if r[0] in 'LT')} entries")
    for p in problems:
        print("CHECK:", p)


if __name__ == "__main__":
    main()
