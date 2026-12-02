"""Extract text from a meet program PDF using PyMuPDF.

Two layers of output:

- `extract_pages(path)` returns a list of `PageContent` objects with per-page
  plaintext, page dimensions, and the raw block/line/span structure. The
  plaintext is what we feed to Claude for name/team identification.
- The downstream highlighting code does NOT use the precomputed span structure
  for matching — it calls `page.search_for(name)` directly because that
  handles ligature variations, soft hyphens, and minor layout quirks better
  than reconstructing strings from spans.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import fitz  # PyMuPDF


@dataclass(slots=True)
class PageContent:
    page_number: int  # 1-indexed for human display
    text: str
    width: float
    height: float


def extract_pages(pdf_path: str | Path) -> list[PageContent]:
    """Open a PDF and return per-page text content."""
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(path)

    pages: list[PageContent] = []
    with fitz.open(path) as doc:
        for idx, page in enumerate(doc, start=1):
            # "text" preserves reading order reasonably well for Hy-Tek style
            # programs (multi-column with consistent line breaks).
            text = page.get_text("text")
            pages.append(
                PageContent(
                    page_number=idx,
                    text=text,
                    width=page.rect.width,
                    height=page.rect.height,
                )
            )
    return pages


def format_pages_for_llm(pages: list[PageContent]) -> str:
    """Render pages into a single LLM-friendly string with page markers."""
    parts: list[str] = []
    for p in pages:
        parts.append(f"===== PAGE {p.page_number} =====\n{p.text.rstrip()}")
    return "\n\n".join(parts)


def page_count(pdf_path: str | Path) -> int:
    with fitz.open(pdf_path) as doc:
        return doc.page_count
