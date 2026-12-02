"""Ask Claude Opus 4.7 to decide which lines to highlight.

The extraction step gave us a roster. The user picked some swimmers and teams
(each with a color). This step asks Claude to walk the program and identify
every line that should be highlighted on behalf of those picks — including
relay rows, relay-leg lines, and duplicate entries across heat sheets.

The backend handles the *mechanics* (finding the bbox of a line and extending
it to the full row width). Claude handles the *decisions* (which lines belong
to which selection, what color, what to do about relays).

Output goes through a tool so we get structured JSON back.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Awaitable, Callable

from anthropic import AsyncAnthropic

from app.config import get_settings
from app.models import ExtractionResult, Selection
from app.services.pdf_extract import PageContent, format_pages_for_llm

log = logging.getLogger(__name__)

ThinkingCallback = Callable[[str], Awaitable[None]]


HIGHLIGHT_PROMPT = """You are highlighting a swim meet or track meet program. The user has already
picked a set of swimmers and teams to highlight (each with their own color).
Your job is to walk the program and identify every line that belongs to one
of those picks, so the entire row — from the name across to the time — can
be marked in the user's chosen color.

You'll receive two things:
- The full text of the program, organized by page.
- The user's selections: each one is a swimmer (with their team) or a team,
  paired with the color they chose.

For each selection, find every line in the document that should be highlighted
on its behalf, guided by these invariants:

- A selected swimmer's color applies to every entry line that names them as a
  participant: individual event entries, relay-leg lines that name them, any
  results row, any heat-sheet row. The same swimmer typically appears many
  times — list each occurrence separately.
- A selected team's color applies to lines that represent that team in the
  meet: relay team rows, team totals, team-roster headers when followed by
  swimmers. Do NOT auto-highlight every individual swimmer on the team —
  those are only highlighted if the swimmer was also explicitly selected.
- When both a swimmer and their team are selected, the swimmer's color wins on
  lines that name that swimmer specifically; the team color stays on
  team-only lines like a relay row where only the team is named.
- Relay handling: if a relay team is selected, its relay row gets the team
  color. If the document names the four legs (sometimes in a separate line or
  in italics under the team row), highlight each named-leg line too: in the
  swimmer's color if that swimmer is also selected, otherwise in the team's
  color.
- Preserve, don't interpret. Highlight the line where a swimmer is marked NS
  or DQ just as you would a regular entry. Do not skip "no time" entries.
- Do not invent. Only return lines that actually appear in the document text
  you were given.

For each line you want highlighted, provide:
- `page`: 1-indexed page number where it appears.
- `line_text`: a distinctive substring of the line — enough that searching
  for that substring on that page uniquely identifies the line. Usually the
  swimmer's name plus a nearby field (time, team code, age) is enough. If a
  swimmer appears multiple times on the same page in different events, make
  the line_text different for each occurrence (include the time or another
  unique nearby token).
- `color`: the hex color from the relevant selection (`#RRGGBB`).
- `reason`: a short one-line note explaining the pick, e.g.
  "Patel, Mia — 50 Free entry" or "Bluefins 200 Medley Relay row".

Also include a brief `notes` field flagging anything you couldn't resolve
(ambiguous names, missing relay legs, layout you couldn't parse) so the user
can sanity-check.

When done, you MUST submit your results by calling the `submit_highlight_plan`
tool. Do not respond with plain prose — the tool call is the only output that
matters."""


PLAN_TOOL = {
    "name": "submit_highlight_plan",
    "description": "Submit the list of lines to highlight, one entry per line per page.",
    "input_schema": {
        "type": "object",
        "properties": {
            "highlights": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "page": {
                            "type": "integer",
                            "description": "1-indexed page number.",
                        },
                        "line_text": {
                            "type": "string",
                            "description": "Distinctive substring of the line to highlight (sufficient to uniquely identify it on the page).",
                        },
                        "color": {
                            "type": "string",
                            "description": "Hex color #RRGGBB.",
                        },
                        "reason": {
                            "type": "string",
                            "description": "Why this line is being highlighted (which selection it serves).",
                        },
                    },
                    "required": ["page", "line_text", "color", "reason"],
                },
            },
            "notes": {
                "type": "string",
                "description": "Anything you flagged, couldn't resolve, or want the user to double-check.",
            },
        },
        "required": ["highlights"],
    },
}


@dataclass
class HighlightPlan:
    page: int
    line_text: str
    color: str
    reason: str

    def __str__(self) -> str:  # for logs
        return f"p{self.page} {self.color} — {self.reason}"


@dataclass
class HighlightPlanResult:
    items: list[HighlightPlan]
    notes: str
    usage: dict


async def plan_highlights(
    pages: list[PageContent],
    extraction: ExtractionResult,
    selections: list[Selection],
    on_thinking: ThinkingCallback | None = None,
    client: AsyncAnthropic | None = None,
) -> HighlightPlanResult:
    """Ask Claude which lines to highlight, with extended thinking.

    Streams thinking deltas to `on_thinking(chunk)` as they arrive so a UI
    can show Claude's reasoning live. The tool_use input arrives at the end
    of the stream and we parse it from `get_final_message()`.
    """
    settings = get_settings()
    if not settings.anthropic_api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set.")

    swimmer_by_id = {s.id: s for s in extraction.swimmers}
    team_by_id = {t.id: t for t in extraction.teams}
    selection_lines: list[str] = []
    for sel in selections:
        if sel.kind == "swimmer":
            sw = swimmer_by_id.get(sel.id)
            if not sw:
                continue
            team_part = f" ({sw.team})" if sw.team else ""
            selection_lines.append(f"- SWIMMER: {sw.name}{team_part}  → color {sel.color}")
        else:
            t = team_by_id.get(sel.id)
            if not t:
                continue
            selection_lines.append(f"- TEAM: {t.name}  → color {sel.color}")

    user_content = (
        "User selections:\n"
        + "\n".join(selection_lines)
        + "\n\n"
        + "Program text by page:\n\n"
        + format_pages_for_llm(pages)
        + "\n\nThink carefully about which lines in the document should be highlighted on behalf of each selection (including relay legs that name a selected swimmer), then return every such line via submit_highlight_plan."
    )

    client = client or AsyncAnthropic(api_key=settings.anthropic_api_key)
    async with client.messages.stream(
        model=settings.extraction_model,
        max_tokens=24000,
        # Opus 4.7 adaptive thinking — high effort because planning over
        # relays and many heat-sheet entries needs careful reasoning.
        thinking={"type": "adaptive"},
        output_config={"effort": "high"},
        tools=[PLAN_TOOL],
        # Thinking forbids forced tool_choice; the prompt insists on the tool call.
        tool_choice={"type": "auto"},
        system=[
            {
                "type": "text",
                "text": HIGHLIGHT_PROMPT,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": user_content}],
    ) as stream:
        async for event in stream:
            if getattr(event, "type", None) != "content_block_delta":
                continue
            delta = getattr(event, "delta", None)
            if delta is None:
                continue
            if getattr(delta, "type", None) == "thinking_delta" and on_thinking is not None:
                chunk = getattr(delta, "thinking", "") or ""
                if chunk:
                    await on_thinking(chunk)
        final = await stream.get_final_message()

    plan_input: dict | None = None
    for block in final.content:
        if getattr(block, "type", None) == "tool_use" and block.name == "submit_highlight_plan":
            plan_input = block.input
            break
    if plan_input is None:
        raise RuntimeError(f"Claude did not call submit_highlight_plan. stop_reason={final.stop_reason}")

    items = [
        HighlightPlan(
            page=int(h["page"]),
            line_text=str(h["line_text"]),
            color=str(h["color"]),
            reason=str(h.get("reason") or ""),
        )
        for h in plan_input.get("highlights", [])
    ]
    notes = plan_input.get("notes") or ""

    usage = {
        "input_tokens": final.usage.input_tokens,
        "output_tokens": final.usage.output_tokens,
        "cache_creation_input_tokens": getattr(final.usage, "cache_creation_input_tokens", 0),
        "cache_read_input_tokens": getattr(final.usage, "cache_read_input_tokens", 0),
    }
    log.info("highlight plan: %d items, usage=%s", len(items), usage)
    if notes:
        log.info("highlight plan notes: %s", notes)

    return HighlightPlanResult(items=items, notes=notes, usage=usage)
