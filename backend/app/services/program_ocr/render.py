"""Draw a parsed meet program as a clean Meet Manager-style PDF.

The program is the line format parse.py writes:
  E|title  R|title (relay)  N|note  S|time|tag  H|heat label|start time
  L|lane|name|age|team|seed|qual   T|lane|team|relay|seed|qual   M|left|right
"""
from __future__ import annotations

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

R, B = "Times-Roman", "Times-Bold"


def read_program(lines: list[str]) -> list[dict]:
    events: list[dict] = []
    for raw in lines:
        p = raw.rstrip("\n").split("|")
        k = p[0]
        if not k:
            continue
        if k in ("E", "R"):
            events.append({"title": p[1], "relay": k == "R", "heats": [], "standards": [], "notes": []})
        elif k == "N":
            events[-1]["notes"].append(p[1])
        elif k == "S":
            events[-1]["standards"].append((p[1], p[2]))
        elif k == "H":
            events[-1]["heats"].append({"label": p[1], "time": p[2], "rows": []})
        elif events and events[-1]["heats"]:
            events[-1]["heats"][-1]["rows"].append(p)
    for ev in events:
        # Qualifier tags (e.g. DIV1) after seed times get their own narrow column.
        ev["qual"] = any(len(r) > 6 and r[-1] for h in ev["heats"] for r in h["rows"] if r[0] in "LT")
    return events


def render_program(lines: list[str], out_path: str, header: dict) -> int:
    """Write the PDF and return its page count.

    header keys: club_name, software_line, meet_title, session_title, columns_per_page.
    """
    events = read_program(lines)
    club = header.get("club_name", "")
    software = header.get("software_line", "")
    meet = header.get("meet_title", "")
    session = header.get("session_title", "")
    W, H = letter
    M, GAP = 22, 8
    ncol = max(1, min(4, int(header.get("columns_per_page") or 3)))
    colw = (W - 2 * M - GAP * (ncol - 1)) / ncol
    FS, LD = 8.6, 10.4
    TOP, BOTTOM = H - 92, 30
    age_x = colw * (0.60 if ncol >= 3 else 0.55)  # right edge of the age column
    team_x = age_x + 4

    c = canvas.Canvas(out_path, pagesize=letter)
    c.setTitle(f"{meet} - {session}".strip(" -") or "Meet Program")
    st = {"page": 0, "col": 0, "y": TOP}

    def draw_header():
        st["page"] += 1
        c.setFont(R, 9)
        c.drawString(M, H - 34, club)
        c.drawRightString(W - M, H - 34, f"{software}  Page {st['page']}".strip())
        c.setFont(B, 12)
        c.drawCentredString(W / 2, H - 54, meet)
        c.drawCentredString(W / 2, H - 70, session)
        c.setLineWidth(0.6)
        for i in range(1, ncol):
            x = M + i * (colw + GAP) - GAP / 2
            c.line(x, TOP + 8, x, BOTTOM)

    def x0():
        return M + st["col"] * (colw + GAP)

    def next_col():
        st["col"] += 1
        if st["col"] >= ncol:
            c.showPage()
            draw_header()
            st["col"] = 0
        st["y"] = TOP

    def room(n):
        return st["y"] - n * LD >= BOTTOM

    def text(x, s, font=R, size=FS, right=False):
        c.setFont(font, size)
        (c.drawRightString if right else c.drawString)(x, st["y"], s)

    def rule():
        c.setLineWidth(0.8)
        c.line(x0(), st["y"] - 2.6, x0() + colw, st["y"] - 2.6)

    def seed_x(ev):
        return colw * 0.86 if ev["qual"] else colw

    def event_title(ev, cont=False):
        text(x0(), ev["title"] + (" (cont.)" if cont else ""), B, 9.4)
        rule()
        st["y"] -= LD + 1
        X = x0()
        if not cont:
            for note in ev["notes"]:
                text(X + 2, note, B)
                st["y"] -= LD
            for t_, tag in ev["standards"]:
                text(X + colw * 0.42, t_, B, right=True)
                text(X + colw * 0.45, tag, B)
                st["y"] -= LD
        if ev["relay"]:
            text(X + 2, "Lane  Team", B)
            text(X + team_x, "Relay", B)
        else:
            text(X + 2, "Lane  Name", B)
            text(X + age_x, "Age", B, right=True)
            text(X + team_x, "Team", B)
        text(X + seed_x(ev), "Seed Time", B, right=True)
        rule()
        st["y"] -= LD + 1

    def draw_heat(h, ev):
        X = x0()
        sx = X + seed_x(ev)
        text(X + 2, h["label"], B)
        if h["time"]:
            text(X + 72, h["time"], B)
        st["y"] -= LD
        for r in h["rows"]:
            k = r[0]
            if k == "L":
                lane, name, age, team, seed = r[1:6]
                text(X + 6, lane)
                text(X + 16, name)
                text(X + age_x, age, right=True)
                text(X + team_x, team)
                text(sx, seed, right=True)
                if len(r) > 6 and r[6]:
                    text(sx + 3, r[6])
            elif k == "T":
                lane, team, rel, seed = r[1:5]
                text(X + 6, lane)
                text(X + 16, team)
                text(X + team_x + 3, rel)
                text(sx, seed, right=True)
                if len(r) > 5 and r[5]:
                    text(sx + 3, r[5])
            elif k == "M":
                text(X + 22, r[1], size=FS - 0.6)
                text(X + colw * 100 / 184, r[2] if len(r) > 2 else "", size=FS - 0.6)
            st["y"] -= LD
        st["y"] -= 1

    draw_header()
    for ev in events:
        if not ev["heats"]:
            continue
        first = ev["heats"][0]
        if not room(2.2 + len(ev["standards"]) + len(ev["notes"]) + 1 + len(first["rows"])):
            next_col()
        elif st["y"] != TOP:
            st["y"] -= 4
        event_title(ev)
        for h in ev["heats"]:
            if not room(1 + len(h["rows"])):
                next_col()
                event_title(ev, cont=True)
            draw_heat(h, ev)
    c.save()
    return st["page"]
