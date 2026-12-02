"""Use Claude Opus 4.7 to identify every swimmer and team in a meet program.

Why Opus 4.7 specifically: Steve has tested Sonnet/Haiku against real swim
meet programs and only Opus 4.7 reliably extracted names without hallucinating
or mis-grouping swimmers by team. Don't silently downgrade.

To offset Opus cost, the long system prompt is sent with
`cache_control: ephemeral` so subsequent extractions within ~5 minutes (same
program, retries, batches) reuse the cache.

Output schema is enforced via tool_use (forced single-tool choice) so we
get a dict back instead of having to parse free-form JSON.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Awaitable, Callable

from anthropic import AsyncAnthropic

from app.config import get_settings
from app.models import ExtractionResult, Swimmer, Team
from app.services.pdf_extract import PageContent, format_pages_for_llm

log = logging.getLogger(__name__)

ThinkingCallback = Callable[[str], Awaitable[None]]


SYSTEM_PROMPT = """You are a swim meet program assistant. The user uploads a swim meet program or
heat sheet. These come in many formats: different software (HY-TEK Meet
Manager, Meet Mobile exports, others), different associations and countries,
prelims / finals / timed finals, short or long course, boys / girls / mixed,
split by age group or not, individual and relay events, sometimes diving. Do
not assume any one layout. Infer this document's structure from the document
itself, then extract a complete, selectable roster of every swimmer and team.

First, characterize the document before extracting:
- What kind of program is it (prelims, finals, timed finals, combined)?
- How is an entry represented: what identifying fields are actually present
  (name, team, age or grade, seed/entry time, heat/lane)? Fields vary and some
  may be absent. Use only what is there.
- How are events delimited, and how do they continue across page breaks?
  Headers may be abbreviated, repeated, or restyled mid-event. Keep tracking
  which event you are in regardless of how the header looks.
- How is gender and age group indicated, if at all?

Then extract, guided by these invariants rather than fixed patterns:
- The unit of a roster is a distinct swimmer. The same swimmer usually appears
  in several events. Deduplicate by identity (name plus team, plus age/grade or
  gender/age-group when present). When identity fields are missing, prefer
  keeping entries separate over merging two people by mistake.
- A team may be written as a full name, a short code, or both, and the same
  team can appear in more than one form. Reconcile the forms into one team
  where you are confident, flag the ones you are not, and never guess a mapping.
  Watch for genuinely different teams with near-identical names; keep them apart.
- Relay entries often name only the team, not the four swimmers. Some formats
  do list relay legs. Record only swimmers actually written in the document.
  Never invent relay members, times, or any entry that is not present.
- Preserve status markers as-is (NS, DQ, NP, scratched, exhibition, no time)
  rather than discarding or interpreting them. Preserve names verbatim,
  including suffixes, hyphens, and multiple surnames.
- Non-swimming events (diving) and unusual sections may use different structure
  (flights, judged scores, no times). Include their athletes too.

Output the full roster, every swimmer included, organized so any individual is
easy to find and select (grouped by team is usually clearest, each swimmer once
with their events). Do not sample or omit names to save space. Alongside it,
briefly state what you detected: program type, which fields were present, and
anything you had to flag or could not resolve, so the user can sanity-check.

You MUST submit your results by calling the `submit_extraction` tool: put
each distinct swimmer in `swimmers` (with their team), each distinct team in
`teams`, and your detection observations and any flags in `notes`. Do not
respond with plain prose — the tool call is the only output that matters."""


EXTRACT_TOOL = {
    "name": "submit_extraction",
    "description": "Submit the deduplicated roster of swimmers and teams found in the program, plus any document-detection notes.",
    "input_schema": {
        "type": "object",
        "properties": {
            "swimmers": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "Swimmer name preserved verbatim from the document (including suffixes, hyphens, multiple surnames).",
                        },
                        "team": {
                            "type": "string",
                            "description": "Team/club exactly as it appears alongside this swimmer.",
                        },
                        "confidence": {
                            "type": "number",
                            "description": "0.0–1.0 confidence this is a real participant in this meet.",
                        },
                    },
                    "required": ["name"],
                },
            },
            "teams": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "Team/club name."}
                    },
                    "required": ["name"],
                },
            },
            "notes": {
                "type": "string",
                "description": "Brief sanity-check summary: detected program type, fields present per entry, anything flagged or unresolved.",
            },
        },
        "required": ["swimmers", "teams"],
    },
}


@dataclass
class RawExtraction:
    swimmers: list[dict]
    teams: list[dict]
    notes: str
    usage: dict  # token usage from Anthropic, for cost telemetry


async def call_claude(
    pages: list[PageContent],
    on_thinking: ThinkingCallback | None = None,
    client: AsyncAnthropic | None = None,
) -> RawExtraction:
    """Run the extraction call against Claude Opus 4.7 with streaming thinking."""
    settings = get_settings()
    if not settings.anthropic_api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set. Add it to backend/.env to run extraction."
        )

    client = client or AsyncAnthropic(api_key=settings.anthropic_api_key)
    user_content = (
        "Extract every swimmer and every team from the following meet program. "
        "When you are done, call the submit_extraction tool.\n\n"
        + format_pages_for_llm(pages)
    )

    async with client.messages.stream(
        model=settings.extraction_model,
        max_tokens=24000,
        # Opus 4.7 uses adaptive thinking + output_config.effort
        # ("low" | "medium" | "high"). High = more reasoning, longer latency.
        thinking={"type": "adaptive"},
        output_config={"effort": "high"},
        tools=[EXTRACT_TOOL],
        # thinking forbids forced tool_choice; the prompt insists on the tool call.
        tool_choice={"type": "auto"},
        system=[
            {
                "type": "text",
                "text": SYSTEM_PROMPT,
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

    tool_input: dict | None = None
    for block in final.content:
        if getattr(block, "type", None) == "tool_use" and block.name == "submit_extraction":
            tool_input = block.input
            break

    if tool_input is None:
        raise RuntimeError(
            f"Claude did not call submit_extraction. stop_reason={final.stop_reason}"
        )

    usage = {
        "input_tokens": final.usage.input_tokens,
        "output_tokens": final.usage.output_tokens,
        "cache_creation_input_tokens": getattr(final.usage, "cache_creation_input_tokens", 0),
        "cache_read_input_tokens": getattr(final.usage, "cache_read_input_tokens", 0),
    }
    log.info("claude extraction usage: %s", usage)
    notes = tool_input.get("notes") or ""
    if notes:
        log.info("claude extraction notes: %s", notes)

    return RawExtraction(
        swimmers=tool_input.get("swimmers", []),
        teams=tool_input.get("teams", []),
        notes=notes,
        usage=usage,
    )


def _norm(s: str) -> str:
    return " ".join(s.strip().split()).casefold()


def dedupe_and_assign_ids(raw: RawExtraction) -> ExtractionResult:
    """Collapse duplicates and assign stable IDs.

    A swimmer is keyed by (normalized_name, normalized_team) — same name on
    different teams stays separate. A team is keyed by normalized_name.
    """
    # Teams first so swimmers can reference them.
    team_by_key: dict[str, Team] = {}
    for t in raw.teams:
        name = (t.get("name") or "").strip()
        if not name:
            continue
        key = _norm(name)
        if key not in team_by_key:
            team_by_key[key] = Team(id=f"t_{len(team_by_key)}", name=name)

    swimmer_by_key: dict[tuple[str, str], Swimmer] = {}
    for s in raw.swimmers:
        name = (s.get("name") or "").strip()
        team = (s.get("team") or "").strip()
        if not name:
            continue
        key = (_norm(name), _norm(team))
        if key in swimmer_by_key:
            continue

        # If swimmer's team isn't already in our teams list, add it — Claude
        # sometimes lists a swimmer with a team variant it didn't include in
        # the standalone teams array.
        if team:
            tkey = _norm(team)
            if tkey not in team_by_key:
                team_by_key[tkey] = Team(id=f"t_{len(team_by_key)}", name=team)

        swimmer_by_key[key] = Swimmer(
            id=f"s_{len(swimmer_by_key)}",
            name=name,
            team=team or None,
            confidence=s.get("confidence"),
        )

    # Count swimmers per team.
    counts: dict[str, int] = {}
    for sw in swimmer_by_key.values():
        if sw.team:
            counts[_norm(sw.team)] = counts.get(_norm(sw.team), 0) + 1
    teams = []
    for key, team in team_by_key.items():
        teams.append(Team(id=team.id, name=team.name, swimmer_count=counts.get(key, 0)))

    return ExtractionResult(
        swimmers=sorted(swimmer_by_key.values(), key=lambda s: s.name.casefold()),
        teams=sorted(teams, key=lambda t: t.name.casefold()),
    )


async def extract_from_pages(
    pages: list[PageContent],
    on_thinking: ThinkingCallback | None = None,
) -> ExtractionResult:
    """High-level entry point: pages → final deduped ExtractionResult."""
    raw = await call_claude(pages, on_thinking=on_thinking)
    return dedupe_and_assign_ids(raw)
