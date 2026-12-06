"""Photos or a scanned PDF of a meet program -> clean, searchable Meet Manager-style PDF.

Steps: Cloud Vision reads every page, the parser rebuilds events and heats and
checks them, and the renderer draws the PDF. No AI model is involved beyond
Cloud Vision's text recognition.
"""
from __future__ import annotations

import re
import threading
import time
from collections import Counter
from dataclasses import dataclass, field

from . import parse, render, vision

# The parser keeps the lane count in a module setting; one conversion at a time.
_LOCK = threading.Lock()

# Warn when less than this share of a page's text became program content.
COVERAGE_WARN = 0.95

# Page header lines that repeat on every page are not program content.
_HEADER_HINTS = ("Swim Club", "PLUNGE", "Meet Program", "MANAGER", "Page")


@dataclass
class Conversion:
    lines: list[str]
    header: dict
    checks: list[str]
    events: int
    entries: int
    pages_in: int
    timings: dict = field(default_factory=dict)
    coverage: dict = field(default_factory=dict)  # page number -> share of text understood
    # For each check: where to look on the page images, plus the rebuilt lines to
    # compare against ({"page", "box", "lines"}), or None when there's no one place.
    check_places: list = field(default_factory=list)
    page_images: list = field(default_factory=list)  # JPEG bytes per page (not saved in JSON)


def header_from_ocr(items, ncols: int) -> dict:
    """Best-effort page header from the text Cloud Vision read on page 1."""
    found: dict = {}
    for it in sorted(items, key=lambda i: (i.page, i.y)):
        if it.kind != "other" or it.page != 1:
            continue
        t = it.text
        if "MANAGER" in t.upper() or "HY-TEK" in t.upper() or re.search(r"Page\s*\d+\s*$", t):
            sw = re.sub(r"\s*-?\s*Page\s*\d+\s*$", "", t).replace("HY-TEK'S", "HY-TEK's")
            found.setdefault("software_line", re.sub(r"(\d)-(\d)", r"\1 - \2", sw))
        elif "Club" in t or "Swim" in t:
            found.setdefault("club_name", t)
        elif re.search(r"20\d\d", t) and ("/" in t or "Champ" in t or "Meet" in t):
            found.setdefault("meet_title", re.sub(r"\s*-\s*", " - ", t))
        elif "Meet Program" in t or "Session" in t:
            found.setdefault("session_title", re.sub(r"\s*-\s*", " - ", t))
    found["columns_per_page"] = ncols
    for k in ("club_name", "software_line", "meet_title", "session_title"):
        found.setdefault(k, "")
    return found


def page_order(results: list[dict]) -> list[int]:
    """Put photos in page order using the "Page N" that Meet Manager prints on every page,
    so people can upload them in any order. If any page has no number, or two pages share
    one, the upload order is kept."""
    nums = []
    for res in results:
        anns = res.get("textAnnotations") or [{}]
        m = re.search(r"\bPage\s*(\d{1,3})\b", anns[0].get("description", ""))
        nums.append(int(m.group(1)) if m else None)
    if None in nums or len(set(nums)) != len(nums):
        return list(range(len(results)))
    return sorted(range(len(results)), key=lambda i: nums[i])


def convert(uploads: list[tuple[str, bytes]], progress=None) -> Conversion:
    """uploads: (filename, bytes) in page order. Photos and PDFs can be mixed.

    progress(stage, done, total) is called as work advances, for a progress bar.
    Stages: preparing, reading, rebuilding.
    """
    report = progress or (lambda stage, done=0, total=0: None)
    times: dict[str, float] = {}
    t = time.time()
    report("preparing", 0, len(uploads))
    pages: list[bytes] = []
    for name, data in uploads:
        pages.extend(vision.pages_from_upload(name, data))
    jpegs = []
    for i, p in enumerate(pages, 1):
        jpegs.append(vision.to_jpeg(p))
        report("preparing", i, len(pages))
    times["prepare images"] = time.time() - t

    t = time.time()
    report("reading", 0, len(jpegs))
    results = vision.read_pages(jpegs, on_page=lambda d, n: report("reading", d, n))
    times["cloud vision"] = time.time() - t

    order = page_order(results)
    results = [results[i] for i in order]
    jpegs = [jpegs[i] for i in order]

    report("rebuilding", 0, 1)
    conv = from_vision(results, pages_in=len(pages), times=times)
    conv.page_images = jpegs
    return conv


def from_vision(results: list[dict], pages_in: int | None = None,
                times: dict | None = None) -> Conversion:
    """Rebuild and check the program from Cloud Vision responses (one per page)."""
    times = dict(times or {})
    t = time.time()
    with _LOCK:
        items, ncols_seen, words_per_page = [], [], {}
        for page_no, res in enumerate(results, 1):
            words = parse.load_words(res)
            words_per_page[page_no] = len(words)
            if len(words) < 5:
                continue
            lines, H = parse.build_lines(words)
            its = parse.extract_items(words, lines, H, page_no)
            ncols_seen.append(parse.assign_columns(its, None, max(w.cx for w in words)))
            items.extend(its)
        if not items:
            raise ValueError("No meet program text was found in those images.")
        ncols = Counter(ncols_seen).most_common(1)[0][0]

        # Drop header lines that repeat across pages before rebuilding events.
        norm = lambda s: re.sub(r"[^a-z]", "", s.lower())  # noqa: E731  (ignores page numbers)
        seen = {(it.page, norm(it.text)) for it in items if it.kind == "other"}
        per_page = Counter(text for _, text in seen)
        n_pages = len(results)
        repeated = {k for k, n in per_page.items() if n >= max(2, n_pages // 2)}
        header = header_from_ocr(items, ncols)
        for it in items:
            if it.kind == "other" and norm(it.text) in repeated:
                it.kind = "header"
        body = [it for it in items if it.kind != "header"]

        parse.MAX_LANE = parse.infer_max_lane(body)
        events, problems = parse.build_program(body)
        rows = parse.finish(events, problems)

        # Coverage: share of each page's text that became program content (or a known
        # header or note). A low share means part of the page was skipped.
        for page_no, n in sorted(words_per_page.items()):
            page_items = [it for it in items if it.page == page_no]
            cov = parse.page_coverage(page_items, n)
            if n >= 5 and cov < COVERAGE_WARN:
                leftovers = [it.text for it in page_items if it.kind == "other"][:3]
                problems.append(
                    f"Page {page_no}: only {cov:.0%} of the text was understood, so part of the page "
                    f"may be missing from the rebuilt program"
                    + (f" (for example: {'; '.join(leftovers)})" if leftovers else ""))
            elif n < 5:
                problems.append(f"Page {page_no}: no program text was found on this page")
        coverage = {p: round(parse.page_coverage([it for it in items if it.page == p], n), 3)
                    for p, n in words_per_page.items()}
        locations = dict(parse.LOCATIONS)
        page_sizes = {}
        for page_no in words_per_page:
            ws = [it.box for it in items if it.page == page_no and it.box]
            if ws:
                page_sizes[page_no] = (max(b[2] for b in ws), max(b[3] for b in ws))
    times["parse and check"] = time.time() - t

    lines = ["|".join(str(x) for x in r) for r in rows]
    checks = [p for p in problems
              if not ("unread text" in p and any(h in p for h in _HEADER_HINTS))]
    check_places = [_place_for(c, locations, page_sizes) for c in checks]
    return Conversion(
        lines=lines,
        header=header,
        checks=checks,
        events=len(events),
        entries=sum(1 for r in rows if r[0] in ("L", "T")),
        pages_in=pages_in if pages_in is not None else len(results),
        timings={k: round(v, 2) for k, v in times.items()},
        coverage=coverage,
        check_places=check_places,
    )


def _place_for(check: str, locations: dict, page_sizes: dict) -> dict | None:
    """Where a check points on the page images, with the rebuilt lines to compare."""
    m = re.match(r"#(\d+) heat (\d+)", check)
    key = (int(m.group(1)), int(m.group(2))) if m else None
    if key is None:
        m = re.match(r"#(\d+)[: ]", check)
        key = (int(m.group(1)), None) if m else None
    if key is not None and key in locations:
        loc, rebuilt = locations[key]
        if loc:
            page, box = loc
            return {"page": page, "box": [round(v) for v in box],
                    "lines": ["|".join(str(x) for x in r) for r in rebuilt]}
    m = re.match(r"Page (\d+):", check)
    if m and int(m.group(1)) in page_sizes:
        w, h = page_sizes[int(m.group(1))]
        return {"page": int(m.group(1)), "box": [0, 0, round(w), round(h)], "lines": []}
    return None


def write_pdf(conv: Conversion, out_path: str, header: dict | None = None) -> int:
    h = dict(conv.header)
    if header:
        h.update({k: v for k, v in header.items() if k in h and isinstance(v, str)})
    return render.render_program(conv.lines, out_path, h)
