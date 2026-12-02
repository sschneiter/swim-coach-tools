"""Ask Claude Opus 4.7 to verify a highlighting job.

This is the third step in the pipeline: after `plan_highlights` chose what to
highlight and `apply_highlight_plan` actually drew the annotations, this
service asks Claude to check the work against the user's original selections
and the document text.

The verification is advisory for MVP — we surface it to the user but don't
auto-loop and fix. If real failure patterns show up in usage, we can add a
second-pass that takes the verification output and adjusts the plan.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Awaitable, Callable

from anthropic import AsyncAnthropic

from app.config import get_settings
from app.models import ExtractionResult, Selection
from app.services.pdf_extract import PageContent, format_pages_for_llm
from app.services.pdf_highlight import AppliedHighlight

log = logging.getLogger(__name__)

ThinkingCallback = Callable[[str], Awaitable[None]]


VERIFY_PROMPT = """You are verifying a swim meet program highlighting job. The user picked
certain swimmers and teams to highlight (each in a chosen color). A planner
then produced a list of lines to highlight, and those highlights were drawn
on the PDF. Your job is to read the program text plus the list of highlights
that were actually applied and check for problems.

For each user selection, check whether every appearance of that swimmer or
team is accounted for. Look especially for:

- Missing appearances of a selected swimmer in events that were on the page
  but not in the applied list.
- Missing relay-leg highlights when a relay swimmer was selected.
- Wrong color (e.g. a swimmer's color should override their team's on lines
  naming that swimmer specifically).
- Highlights applied to lines that don't actually represent that swimmer or
  team (false positives).
- Lines the planner asked to highlight where the applied list shows
  `applied: false` — the searcher couldn't find that text in the PDF.

Be brief and concrete. Don't list everything that's correct; only list issues.
If there are no issues, return an empty `issues` array and a one-sentence
positive summary.

You MUST submit your report by calling the `submit_verification` tool. Do not
respond with plain prose — the tool call is the only output that matters."""


VERIFY_TOOL = {
    "name": "submit_verification",
    "description": "Submit the verification report for a highlighting job.",
    "input_schema": {
        "type": "object",
        "properties": {
            "summary": {
                "type": "string",
                "description": "One short sentence — overall judgment of the highlighting.",
            },
            "issues": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "kind": {
                            "type": "string",
                            "enum": [
                                "missing",
                                "extra",
                                "wrong_color",
                                "wrong_line",
                                "not_applied",
                                "other",
                            ],
                            "description": "Category of issue.",
                        },
                        "description": {
                            "type": "string",
                            "description": "What's wrong, in one sentence.",
                        },
                        "suggestion": {
                            "type": "string",
                            "description": "What the fix would be (free-text; advisory).",
                        },
                    },
                    "required": ["kind", "description"],
                },
            },
        },
        "required": ["summary"],
    },
}


@dataclass
class VerificationIssue:
    kind: str
    description: str
    suggestion: str = ""


@dataclass
class VerificationResult:
    summary: str
    issues: list[VerificationIssue]
    usage: dict


async def verify_highlights(
    pages: list[PageContent],
    extraction: ExtractionResult,
    selections: list[Selection],
    applied: list[AppliedHighlight],
    on_thinking: ThinkingCallback | None = None,
    client: AsyncAnthropic | None = None,
) -> VerificationResult:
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

    applied_lines: list[str] = []
    for a in applied:
        marker = "OK" if a.applied else "NOT FOUND"
        matched = f"  matched=\"{a.matched_text[:80]}\"" if a.matched_text else ""
        applied_lines.append(
            f"- p{a.page} [{marker}] {a.color} — {a.reason}\n"
            f"    needle=\"{a.line_text[:80]}\"{matched}"
        )

    user_content = (
        "User selections:\n"
        + "\n".join(selection_lines)
        + "\n\nHighlights that were applied (or attempted):\n"
        + "\n".join(applied_lines)
        + "\n\nProgram text by page:\n\n"
        + format_pages_for_llm(pages)
        + "\n\nReturn your report via submit_verification."
    )

    client = client or AsyncAnthropic(api_key=settings.anthropic_api_key)
    async with client.messages.stream(
        model=settings.extraction_model,
        max_tokens=12000,
        # Adaptive thinking — medium effort: verifying is checking existing
        # work, less open-ended than planning, so don't burn a high budget.
        thinking={"type": "adaptive"},
        output_config={"effort": "medium"},
        tools=[VERIFY_TOOL],
        # Thinking forbids forced tool_choice; the prompt insists on the tool call.
        tool_choice={"type": "auto"},
        system=[
            {
                "type": "text",
                "text": VERIFY_PROMPT,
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

    payload: dict | None = None
    for block in final.content:
        if getattr(block, "type", None) == "tool_use" and block.name == "submit_verification":
            payload = block.input
            break
    if payload is None:
        raise RuntimeError(f"Claude did not call submit_verification. stop_reason={final.stop_reason}")

    issues = [
        VerificationIssue(
            kind=str(i.get("kind", "other")),
            description=str(i.get("description", "")),
            suggestion=str(i.get("suggestion", "")),
        )
        for i in (payload.get("issues") or [])
    ]
    usage = {
        "input_tokens": final.usage.input_tokens,
        "output_tokens": final.usage.output_tokens,
        "cache_read_input_tokens": getattr(final.usage, "cache_read_input_tokens", 0),
        "cache_creation_input_tokens": getattr(final.usage, "cache_creation_input_tokens", 0),
    }
    log.info("verification: %d issues, usage=%s", len(issues), usage)

    return VerificationResult(
        summary=str(payload.get("summary", "")),
        issues=issues,
        usage=usage,
    )
