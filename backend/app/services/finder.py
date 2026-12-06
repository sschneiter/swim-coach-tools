"""Smart find: locate a swimmer's (or team's) rows in a laid-out program.

Works on ``layout.Line`` objects, so it is format-agnostic. What it knows:

- Names appear as "Last, First M", "Last, First", "LAST, FIRST" or
  "First Last"; first names may be truncated by narrow columns ("Gra") or
  carry a nickname ("Payton or PJ").
- Relay legs appear as "1) Last, First 10" (often several per line) or, in
  3-column layouts, without the "1)" prefix. A leg highlights its own span
  plus the relay team row above it.
- Lines that are not entries must never be highlighted: page headers
  ("HY-TEK's MEET MANAGER"), record lines ("Meet Record: 1:02.33 2019 ...").
- Team selections match a team code with or without its LSC suffix
  ("CHCC" matches "CHCC-CO") or the full team name.

No format catalog: if a program's rows are horizontal runs of words with a
name in them, this finds them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable, Literal

from app.services.layout import Line, PageLayout, Word, normalize

_YEAR = re.compile(r"^((19|20)\d{2}|\d{1,2}/\d{1,2}/(19|20)?\d{2}|(19|20)\d{2}-\d{2}-\d{2})$")  # year or date
_LEG_MARK = re.compile(r"^\d\)$")
_LEG_MARK_GLUED = re.compile(r"^\d\)(.+)$")
_AGE = re.compile(r"^[MWFB]?\d{1,2}$")  # "10", or "M7"/"W12" in mixed relays
_EVENT_HDR = re.compile(r"^(event|#\d+)", re.I)
_TIME = re.compile(r"^[xXjJ]?(\d{1,2}:)?\d{1,2}\.\d{2}[A-Za-z#*$!]*$|^[xX]?(nt|ns|nt\w*)$", re.I)
_SUFFIXES = {"ii", "iii", "iv", "jr", "sr"}
_PARTICLES = {"de", "del", "della", "la", "le", "van", "von", "der", "den", "da", "di", "du", "st", "dos", "das", "mac", "ten", "ter"}


@dataclass(slots=True)
class Query:
    kind: Literal["swimmer", "team"]
    text: str
    team: str | None = None  # optional constraint for swimmers
    color: str = "#FFEB3B"


@dataclass(slots=True)
class Hit:
    page: int
    x0: float
    y0: float
    x1: float
    y1: float
    kind: Literal["entry", "leg", "relay_row", "team_row"]
    line_text: str
    matched_name: str = ""
    team: str = ""


@dataclass(slots=True)
class FindResult:
    query: Query
    hits: list[Hit] = field(default_factory=list)
    identities: dict[str, int] = field(default_factory=dict)  # "Smith, Jane A (DALT)" -> rows


# ---------------------------------------------------------------------------
# Line classification
# ---------------------------------------------------------------------------


def _looks_like_content(line: Line) -> bool:
    if not line.words:
        return False
    first = line.words[0]
    if is_event_header(line) or first.norm in {"heat", "flight", "lane", "alternates"}:
        return True
    if _LEG_MARK.match(first.text) or _LEG_MARK_GLUED.match(first.text):
        return True
    if first.text.isdigit() and any(w.text.endswith(",") for w in line.words):
        return True
    # A heat continued from the last column, even when its first word is cut off: "... (#31 Girls"
    if any(w.text.startswith(("(#", "(Event")) for w in line.words):
        return True
    # A swimmer row whose lane number is missing (cut off at a photo's edge): "Last, First ... 1:35.45"
    return any(w.text.endswith(",") for w in line.words[:2]) and bool(_SEED_END.match(line.words[-1].text))


_SEED_END = re.compile(r"^X?(?:(?:\d{1,2}:)?\d{1,2}\.\d{2}|NT)$")


def content_top(lines: list[Line]) -> float:
    """y where the program body starts; everything above is page header."""
    tops = [ln.y0 for ln in lines if _looks_like_content(ln)]
    return min(tops) - 0.5 if tops else 0.0


def is_header_line(line: Line, top: float | None = None) -> bool:
    if top is not None and line.y1 <= top:
        return True
    norms = {w.norm for w in line.words}
    return "hy-teks" in norms or ("meet" in norms and "manager" in norms and "page" in norms)


def is_record_line(line: Line) -> bool:
    """Record / standard lines name past swimmers next to a year: never highlight."""
    if line.is_record:
        return True
    texts = [w.text for w in line.words]
    has_year = any(_YEAR.match(t.strip(",.")) for t in texts)
    if not has_year:
        return False
    has_tag = any(t.endswith(":") or ":" in t and not _TIME.match(t) for t in texts)
    has_record_word = any(w.norm.startswith("record") for w in line.words)
    # Entry rows start with a lane/place number or relay leg; record lines don't.
    # (Rows can carry a 4-digit birth year, so a year alone isn't enough.)
    starts_like_row = bool(texts) and (texts[0].isdigit() or bool(_LEG_MARK.match(texts[0])))
    return has_tag or has_record_word or not starts_like_row


def _ends_record_block(line: Line) -> bool:
    """True if this line clearly starts something new after a record block."""
    if not line.words:
        return True
    first = line.words[0]
    if is_event_header(line) or first.norm in {"heat", "flight", "lane", "alternates", "name"}:
        return True
    if first.text.isdigit() or _LEG_MARK.match(first.text) or _LEG_MARK_GLUED.match(first.text):
        return True
    return bool(_TIME.match(first.text))  # a standards line "1:27.92 SCUT"


def is_event_header(line: Line) -> bool:
    return bool(line.words) and bool(_EVENT_HDR.match(line.words[0].text))


def _line_is_relay_context(line: Line) -> bool:
    return any(w.norm == "relay" for w in line.words)


def _is_leg_line(line: Line) -> bool:
    return any(_LEG_MARK.match(w.text) or _LEG_MARK_GLUED.match(w.text) for w in line.words)


def _starts_with_lane(line: Line) -> bool:
    return bool(line.words) and line.words[0].text.isdigit()


# ---------------------------------------------------------------------------
# Name matching
# ---------------------------------------------------------------------------


def _name_splits(query: str) -> list[tuple[list[str], list[str]]]:
    """Return (first_tokens, last_tokens) candidates for a typed name."""
    if "," in query:
        last, first = query.split(",", 1)
        return [([normalize(t) for t in first.split() if normalize(t)],
                 [normalize(t) for t in last.split() if normalize(t)])]
    toks = [normalize(t) for t in query.split() if normalize(t)]
    if len(toks) < 2:
        return [([], toks)]  # last name only
    return [(toks[:k], toks[k:]) for k in range(1, len(toks))]


def _first_matches(pdf_first: str, q_first: str) -> bool:
    if not pdf_first or not q_first:
        return False
    if pdf_first == q_first:
        return True
    if len(q_first) == 1:  # typed an initial
        return pdf_first.startswith(q_first)
    # Column truncation: "Gra" for "Grace" (need 3+ chars to avoid noise).
    if len(pdf_first) >= 3 and q_first.startswith(pdf_first):
        return True
    return False


def _strip_leg(norm: str) -> str:
    m = re.match(r"^\d\)(.*)$", norm)
    return m.group(1) if m else norm


def match_name_spans(line: Line, query: str) -> list[tuple[int, int]]:
    """Word-index spans [start, end) where the typed name occurs in the line."""
    words = line.words
    norms = [_strip_leg(normalize(w.text)) for w in words]
    raw = [w.text for w in words]
    spans: list[tuple[int, int]] = []
    for first, last in _name_splits(query):
        L = len(last)
        for i in range(len(words) - L + 1):
            if norms[i : i + L] != last:
                continue
            last_end = i + L  # index after last-name tokens
            # "Manis II, Kevin": a generational suffix may sit before the comma.
            if not raw[last_end - 1].endswith(",") and last_end < len(words) \
                    and norms[last_end] in _SUFFIXES and raw[last_end].endswith(","):
                last_end += 1
            comma_style = raw[last_end - 1].endswith(",")
            # "Anthony Adams, Jr.": the comma introduces a suffix, not a first name.
            if comma_style and last_end < len(words) and norms[last_end].rstrip(".") in _SUFFIXES:
                comma_style = False
            if comma_style:
                if not first:
                    spans.append((i, last_end))
                    continue
                j = last_end
                # "Lavender, EXH Beckham": skip a status mark, unless it is the first name itself
                # ("Zarlengo, X").
                while j < len(words) and norms[j] in _SKIP_MARKS and not _first_matches(norms[j], first[0]):
                    j += 1
                if j < len(words) and _first_matches(norms[j], first[0]):
                    end = j + 1
                    # Swallow extra first-name tokens / middle initial.
                    for extra in first[1:]:
                        if end < len(words) and _first_matches(norms[end], extra):
                            end += 1
                    if end < len(words) and len(norms[end]) == 1 and raw[end].isalpha():
                        end += 1
                    spans.append((i, end))
            else:
                # "First Last" order.
                if not first:
                    continue
                F = len(first)
                s = i - F
                if s >= 0 and all(_first_matches(norms[s + k], first[k]) for k in range(F)):
                    spans.append((s, last_end))
    # De-duplicate overlapping spans.
    spans = sorted(set(spans))
    out: list[tuple[int, int]] = []
    for sp in spans:
        if out and sp[0] < out[-1][1]:
            continue
        out.append(sp)
    return out


_CLASS_YEAR = {"fr", "so", "jr", "sr", "5y", "gr"}
_SKIP_MARKS = {"exh", "x", "b"}
_STATUS = {"np", "ns", "dq", "scr", "dns", "dfs", "nt"}


def _is_team_token(t: str) -> bool:
    return (
        bool(t)
        and t[:1].isalnum()
        and not t.endswith(",")
        and not _TIME.match(t)
        and not _AGE.match(t)
        and not _LEG_MARK.match(t)
        and not _LEG_MARK_GLUED.match(t)
        and not set(t) <= set("_")
        and t.lower() not in _SKIP_MARKS
        and t.lower() not in _CLASS_YEAR
        and t.lower() not in _STATUS
    )


def trailing_fields(words: list[Word], k: int) -> tuple[str, str]:
    """(age_or_year, team) reading forward from index k (just after a name)."""
    age = ""
    while k < len(words) and words[k].text.lower() in _SKIP_MARKS:
        k += 1
    if k < len(words) and (_AGE.match(words[k].text) or words[k].text.lower() in _CLASS_YEAR):
        age = words[k].text
        k += 1
    while k < len(words) and words[k].text.lower() in _SKIP_MARKS:
        k += 1
    toks: list[str] = []
    while k < len(words) and len(toks) < 4 and _is_team_token(words[k].text):
        toks.append(words[k].text)
        k += 1
    return age, " ".join(toks)


def _span_identity(line: Line, span: tuple[int, int]) -> tuple[str, str]:
    """Readable name for a match plus the team token following the age, if any."""
    words = line.words
    name = " ".join(w.text for w in words[span[0] : span[1]] if w.norm not in _SKIP_MARKS)
    name = re.sub(r"^\d\)\s*", "", name)
    _age, team = trailing_fields(words, span[1])
    return name, team


def _team_base(t: str) -> str:
    """'EVER-CO' -> 'ever', 'Evergreen-CO' -> 'evergreen' (drop the LSC suffix)."""
    n = normalize(t)
    return n.rsplit("-", 1)[0] if re.search(r"-[a-z]{2,3}$", n) else n


def _team_matches(token: str, team_query: str) -> bool:
    t = normalize(token)
    q = normalize(team_query)
    if not t or not q:
        return False
    if t == q or t.startswith(q + "-") or q.startswith(t + "-"):
        return True
    # Abbreviation vs full name: "DALT" ~ "Dalton", "EVER-CO" ~ "Evergreen-CO".
    tb, qb = _team_base(token), _team_base(team_query)
    return len(min(tb, qb, key=len)) >= 3 and (tb.startswith(qb) or qb.startswith(tb))


def _line_has_team(line: Line, team_query: str) -> bool:
    q_tokens = [normalize(t) for t in team_query.split() if normalize(t)]
    if len(q_tokens) == 1:
        return any(_team_matches(w.text, team_query) for w in line.words)
    norms = [w.norm for w in line.words]
    n = len(q_tokens)
    return any(norms[i : i + n] == q_tokens for i in range(len(norms) - n + 1))


# ---------------------------------------------------------------------------
# Rectangles
# ---------------------------------------------------------------------------


def _row_rect(line: Line) -> tuple[float, float, float, float]:
    x0 = min(line.col_x0, line.words[0].x0) - 1.5
    x1 = max(line.col_x1, line.words[-1].x1) + 1.5
    return x0, line.y0 - 1.0, x1, line.y1 + 0.5


def _leg_rect(line: Line, span: tuple[int, int]) -> tuple[float, float, float, float]:
    words = line.words
    start = span[0]
    if start > 0 and _LEG_MARK.match(words[start - 1].text):
        start -= 1
    end = span[1]
    # Extend over the age that follows a leg name, but stop at the next leg.
    while end < len(words) and not _LEG_MARK.match(words[end].text):
        if _AGE.match(words[end].text):
            end += 1
            break
        if words[end].text.endswith(","):  # next swimmer's last name
            break
        end += 1
    chosen = words[start:end]
    return (
        min(w.x0 for w in chosen) - 1.5,
        line.y0 - 1.0,
        max(w.x1 for w in chosen) + 1.5,
        line.y1 + 0.5,
    )


# ---------------------------------------------------------------------------
# Main entry points
# ---------------------------------------------------------------------------


def _tighten_columns(pl: PageLayout, top: float) -> None:
    """Size each column by its numbered rows so headers/footers can't stretch it."""
    for ci in range(len(pl.columns)):
        rows = [ln for ln in pl.lines if ln.column == ci and ln.y0 > top
                and ln.words and ln.words[0].text.isdigit() and len(ln.words) >= 3]
        if len(rows) < 2:
            continue
        x0 = min(ln.words[0].x0 for ln in rows)
        x1 = max(ln.words[-1].x1 for ln in rows)
        for ln in pl.lines:
            if ln.column == ci:
                ln.col_x0, ln.col_x1 = x0, x1


def _iter_lines(pages: Iterable[PageLayout]):
    """Yield (line, in_relay_event, previous_lines_in_column)."""
    for pl in pages:
        top = content_top(pl.lines)
        for ln in pl.lines:
            ln.content_top = top
        _tighten_columns(pl, top)
        relay = False
        by_col: dict[int, list[Line]] = {}
        in_record: dict[int, bool] = {}
        for line in pl.lines:
            col_lines = by_col.setdefault(line.column, [])
            # Record holders can wrap onto following lines ("Jacob Kelly, Corby
            # Furrer"); keep treating lines as record text until a row/header.
            if is_record_line(line):
                in_record[line.column] = True
            elif in_record.get(line.column) and not _ends_record_block(line):
                line.is_record = True
            else:
                in_record[line.column] = False
            if is_event_header(line) or (line.words and line.words[0].norm == "heat"
                                         and any(w.text.startswith("(") for w in line.words)):
                relay = _line_is_relay_context(line)
            yield line, relay, col_lines
            col_lines.append(line)





def _relay_team_row(prev: list[Line]) -> Line | None:
    for line in reversed(prev[-6:]):
        if _is_leg_line(line):
            continue
        if _starts_with_lane(line) and not is_record_line(line):
            return line
        break
    return None


def _name_key(last: str, first: str) -> str:
    return f"{normalize(last)}|{normalize(first)}"


def _leg_name_keys(line: Line) -> list[str]:
    keys = []
    w = line.words
    for i, x in enumerate(w):
        t = _LEG_MARK_GLUED.match(x.text).group(1) if _LEG_MARK_GLUED.match(x.text) else x.text
        if t.endswith(",") and i + 1 < len(w):
            keys.append(_name_key(t, w[i + 1].text))
    return keys


_RELAY_LETTER = re.compile(r"^[A-H]$")


def relay_row_team(line: Line) -> str:
    """'6 5A-Ralston Valley C NT' -> '5A-Ralston Valley' (lane, team, relay letter, time)."""
    toks: list[str] = []
    for w in line.words[1:]:
        if _RELAY_LETTER.match(w.text) or _TIME.match(w.text) or w.text.lower() in _SKIP_MARKS:
            break
        toks.append(w.text)
        if len(toks) == 5:
            break
    return " ".join(toks)


def _is_relay_row(line: Line, in_relay: bool) -> bool:
    w = line.words
    return in_relay and len(w) > 1 and w[0].text.isdigit() and not _is_leg_line(line) \
        and not any(x.text.endswith(",") for x in w)


def team_aliases(pages: list[PageLayout]) -> dict[str, set[str]]:
    """Learn which relay-row team spellings mean which entry team codes.

    Entries say "AWST-CO"; relay rows say "Awest-CO". The program itself links
    them: the swimmers listed under an "Awest-CO" relay have "AWST-CO" on their
    own entries. Returns {normalized relay team: {normalized entry team codes}}.
    """
    entry_team: dict[str, str] = {}
    relay_legs: list[tuple[str, list[str]]] = []
    current: tuple[str, list[str]] | None = None
    for line, in_relay, _prev in _iter_lines(pages):
        if is_header_line(line, line.content_top) or is_record_line(line) or not line.words:
            continue
        w = line.words
        if not in_relay:
            current = None
            if w[0].text.isdigit():
                for i, x in enumerate(w):
                    if x.text.endswith(",") and i + 1 < len(w):
                        _age, team = trailing_fields(w, i + 2 if i + 2 <= len(w) else i + 1)
                        if not team and i + 2 < len(w):
                            _age, team = trailing_fields(w, i + 3)
                        if team:
                            entry_team[_name_key(x.text, w[i + 1].text)] = normalize(team)
                        break
            continue
        if _is_leg_line(line) or (current and not w[0].text.isdigit()):
            if current:
                current[1].extend(_leg_name_keys(line) or [
                    _name_key(x.text, w[i + 1].text) for i, x in enumerate(w[:-1])
                    if x.text.endswith(",")])
        elif _is_relay_row(line, True):
            current = (normalize(relay_row_team(line)), [])
            relay_legs.append(current)
    votes: dict[str, dict[str, int]] = {}
    for relay_team, keys in relay_legs:
        for k in keys:
            if k in entry_team:
                v = votes.setdefault(relay_team, {})
                v[entry_team[k]] = v.get(entry_team[k], 0) + 1
    return {rt: {t for t, n in v.items() if n >= 2 or n == max(v.values())} for rt, v in votes.items()}


def find(pages: list[PageLayout], query: Query) -> FindResult:
    res = FindResult(query=query)
    seen: set[tuple[int, float, float, float]] = set()
    aliases = team_aliases(pages) if query.kind == "team" else {}
    q_norm = normalize(" ".join(query.text.split()))
    # Spellings this program links to the selected team, in both directions:
    # picked an entry code -> its relay-row spellings; picked a relay spelling
    # -> the entry codes of the swimmers on those relays.
    relay_spellings = {rt for rt, codes in aliases.items()
                       if any(_team_matches(c, query.text) or c == q_norm for c in codes)}
    entry_codes = set(aliases.get(q_norm, set()))

    def add(hit: Hit) -> None:
        key = (hit.page, round(hit.x0), round(hit.y0), round(hit.x1))
        if key not in seen:
            seen.add(key)
            res.hits.append(hit)

    for line, in_relay, prev in _iter_lines(pages):
        if is_header_line(line, line.content_top) or is_record_line(line):
            continue
        if query.kind == "team":
            if is_event_header(line):
                continue
            via_alias = _is_relay_row(line, in_relay) and \
                normalize(relay_row_team(line)) in relay_spellings
            via_code = any(_line_has_team(line, c) for c in entry_codes)
            if not (_line_has_team(line, query.text) or via_alias or via_code):
                continue
            kind = "relay_row" if in_relay else "team_row"
            add(Hit(line.page, *_row_rect(line), kind=kind, line_text=line.text, team=query.text))
            continue

        for span in match_name_spans(line, query.text):
            name, team = _span_identity(line, span)
            is_leg = _is_leg_line(line) or (in_relay and not _starts_with_lane(line))
            team_row = _relay_team_row(prev) if is_leg else None
            if is_leg and team_row is not None and not team:
                team = next((w.text for w in team_row.words[1:] if w.text[:1].isalpha()), "")
            # The team only disambiguates same-named swimmers on individual
            # entries. Relay rows often spell the team differently ("EVER-CO"
            # on entries vs "Evergreen-CO" on relays), so never veto a leg.
            if query.team and not is_leg and team and not _team_matches(team, query.team):
                continue
            ident = f"{name} ({team})" if team else name
            res.identities[ident] = res.identities.get(ident, 0) + 1
            if is_leg:
                add(Hit(line.page, *_leg_rect(line, span), kind="leg",
                        line_text=line.text, matched_name=name, team=team))
                if team_row is not None:
                    add(Hit(team_row.page, *_row_rect(team_row), kind="relay_row",
                            line_text=team_row.text, matched_name=name, team=team))
            else:
                add(Hit(line.page, *_row_rect(line), kind="entry",
                        line_text=line.text, matched_name=name, team=team))
    return res


# ---------------------------------------------------------------------------
# Suggestions (type-ahead) — best effort, never required for correctness.
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class Suggestion:
    name: str
    team: str
    age: str
    count: int


def _first_last_names(words: list[Word]) -> list[tuple[str, str, str]]:
    """'First Last 10 School' rows (IHSAA style), after a lane number or "1)" leg mark."""
    out: list[tuple[str, str, str]] = []
    i = 0
    while i < len(words):
        t = words[i].text
        if t.isdigit() or _LEG_MARK.match(t):
            j = i + 1
            toks: list[str] = []
            while j < len(words) and words[j].text[:1].isupper() and words[j].text.replace(
                    "-", "").replace(".", "").replace("'", "").replace(",", "").isalpha() \
                    and len(toks) < 5:
                toks.append(words[j].text)
                j += 1
            # A name must be followed by an age/year, else it's a team row.
            if 2 <= len(toks) <= 4 and j < len(words) and (
                    _AGE.match(words[j].text) or words[j].text.lower() in _CLASS_YEAR):
                age, team = trailing_fields(words, j)
                out.append((" ".join(toks), age, team))
                i = j
                continue
        i += 1
    return out


def _alpha_key(name: str) -> tuple[str, str]:
    """Sort by last name, then first: "Smith, Jane" and "Jane Smith" both -> (smith, jane)."""
    if "," in name:
        last, _, first = name.partition(",")
    else:
        parts = name.split()
        last, first = (parts[-1], " ".join(parts[:-1])) if len(parts) > 1 else (name, "")
    return normalize(last.replace(" ", "")), normalize(first.replace(" ", ""))


def _team_sort_key(team: str) -> str:
    """Alphabetical, ignoring classification prefixes like "5A-" so Chatfield sorts under C."""
    return normalize(re.sub(r"^\d[A-Z]-", "", team).replace(" ", ""))


def _merge_truncated(people: list[Suggestion]) -> list[Suggestion]:
    """Fold "Castelo, Charlo" into "Castelo, Charlotte" (narrow-column truncation)."""
    def split(n: str) -> tuple[str, str]:
        last, _, first = n.partition(",")
        return normalize(last), normalize(first.split()[0]) if first.split() else ""

    by_last: dict[str, list[Suggestion]] = {}
    for p in people:
        by_last.setdefault(split(p.name)[0], []).append(p)
    out: list[Suggestion] = []
    for group in by_last.values():
        group.sort(key=lambda p: -len(split(p.name)[1]))
        kept: list[Suggestion] = []
        for p in group:
            f = split(p.name)[1]
            host = next((k for k in kept if len(f) >= 3 and split(k.name)[1].startswith(f)
                         and f != split(k.name)[1]
                         and (not p.team or not k.team or normalize(p.team) == normalize(k.team))),
                        None)
            if host:
                host.count += p.count
                host.age = host.age or p.age
                host.team = host.team or p.team
            else:
                kept.append(p)
        out.extend(kept)
    return sorted(out, key=lambda s: _alpha_key(s.name))


def suggest_index(pages: list[PageLayout]) -> tuple[list[Suggestion], list[tuple[str, int]]]:
    """Collect "Last, First" names (with age/team) and team codes from the program."""
    people: dict[tuple[str, str], Suggestion] = {}
    teams: dict[str, int] = {}
    relay_teams: dict[str, int] = {}
    for line, _relay, _prev in _iter_lines(pages):
        if is_header_line(line, line.content_top) or is_record_line(line) or is_event_header(line):
            continue
        if _is_relay_row(line, _relay):
            rt = relay_row_team(line)
            if rt:
                relay_teams[rt] = relay_teams.get(rt, 0) + 1
            continue
        words = line.words
        name_commas = [i for i, w in enumerate(words) if w.text.endswith(",") and not (
            i + 1 < len(words) and words[i + 1].norm.rstrip(".") in _SUFFIXES)]
        if not name_commas:
            for name, age, team in _first_last_names(words):
                key = (normalize(name), "")
                if key in people:
                    people[key].count += 1
                else:
                    people[key] = Suggestion(name=name, team=team, age=age, count=1)
                if team:
                    teams[team] = teams.get(team, 0) + 1
            continue
        for i, w in enumerate(words):
            t = w.text
            m = _LEG_MARK_GLUED.match(t)
            if m:
                t = m.group(1)
            if not (t.endswith(",") and len(t) > 2 and t[0].isalpha()):
                continue
            # Multi-word last names: particles ("De Jager,") or suffixes ("Manis II,").
            s = i
            if words[i].norm in _SUFFIXES and i > 0:
                s -= 1
            while s > 0 and words[s - 1].norm in _PARTICLES:
                s -= 1
            f = i + 1
            while f < len(words) and words[f].norm in _SKIP_MARKS:
                f += 1
            if f < len(words) and words[f].norm.rstrip(".") in _SUFFIXES:
                continue  # "Anthony Adams, Jr." is First Last + suffix, not "Last, First"
            if f >= len(words) or not words[f].text[:1].isalpha():
                continue
            e = f + 1
            # Middle initial, or a second first name followed by an age ("Aubrey Mae 17").
            if e < len(words) and len(words[e].text) == 1 and words[e].text.isalpha() \
                    and words[e].norm not in _SKIP_MARKS:
                e += 1
            elif e + 1 < len(words) and words[e].text[:1].isupper() and words[e].text.isalpha() \
                    and words[e].norm not in _SKIP_MARKS and _AGE.match(words[e + 1].text):
                e += 1
            first_tokens = [x.text for x in words[f:e]]
            name = " ".join([x.text for x in words[s : i + 1]] + first_tokens)
            name = re.sub(r"^\d\)\s*", "", name)
            age, team = trailing_fields(words, e)
            if team:
                teams[team] = teams.get(team, 0) + 1
            nkey = normalize(name)
            existing = people.get((nkey, ""))
            if existing is not None and (not team or not existing.team or
                                         normalize(existing.team) == normalize(team)):
                existing.count += 1
                existing.age = existing.age or age
                existing.team = existing.team or team
            elif (nkey, normalize(team)) in people:
                people[(nkey, normalize(team))].count += 1
            elif existing is None:
                people[(nkey, "")] = Suggestion(name=name, team=team, age=age, count=1)
            else:
                people[(nkey, normalize(team))] = Suggestion(name=name, team=team, age=age, count=1)
    plist = _merge_truncated(list(people.values()))
    total = sum(teams.values()) or 1
    teams = {t: n for t, n in teams.items() if n >= max(3, total * 0.02)}
    # Relay-row teams: count toward the entry code they alias to; otherwise list
    # them on their own (relay-only meets have no entry codes at all).
    aliases = team_aliases(pages)
    by_norm = {normalize(t): t for t in teams}
    for rt, n in relay_teams.items():
        codes = [by_norm[c] for c in aliases.get(normalize(rt), set()) if c in by_norm]
        exact = by_norm.get(normalize(rt))
        if codes or exact:
            target = exact or codes[0]
            teams[target] = teams.get(target, 0) + n
        elif n >= 1:
            teams[rt] = n
    tlist = sorted(teams.items(), key=lambda kv: _team_sort_key(kv[0]))
    return plist, tlist
