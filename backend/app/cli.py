"""CLI for testing the PDF pipeline without spinning up the FastAPI server.

Examples:

    # 1. See what the raw page text looks like (debug extraction issues)
    smpr pages tests/fixtures/sample.pdf

    # 2. Run Claude extraction and save the result
    smpr extract tests/fixtures/sample.pdf -o extracted.json

    # 3. Hand-edit selections.json based on extracted.json, then:
    smpr highlight tests/fixtures/sample.pdf extracted.json selections.json out.pdf
"""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from app.models import ExtractionResult, Selection
from app.services.llm_extract import extract_from_pages
from app.services.pdf_extract import extract_pages, format_pages_for_llm, page_count
from app.services.pdf_highlight import highlight_pdf

app = typer.Typer(no_args_is_help=True, add_completion=False)
console = Console()


def _setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s — %(message)s")


@app.command()
def pages(pdf: Path) -> None:
    """Print the raw plaintext PyMuPDF reads from each page."""
    _setup_logging()
    console.print(f"[bold]{pdf.name}[/] — {page_count(pdf)} pages")
    text = format_pages_for_llm(extract_pages(pdf))
    console.print(text)


@app.command()
def extract(
    pdf: Path,
    output: Path | None = typer.Option(None, "--output", "-o", help="Write JSON here instead of stdout"),
) -> None:
    """Run the PyMuPDF + Claude pipeline and emit ExtractionResult JSON."""
    _setup_logging()
    if not pdf.exists():
        console.print(f"[red]File not found:[/] {pdf}")
        raise typer.Exit(1)

    pgs = extract_pages(pdf)
    console.print(f"[dim]Extracted {len(pgs)} pages from {pdf.name}; calling Claude…[/]")
    result = asyncio.run(extract_from_pages(pgs))

    _print_summary(result)

    payload = result.model_dump_json(indent=2)
    if output:
        output.write_text(payload)
        console.print(f"[green]Saved extraction to {output}[/]")
    else:
        console.print(payload)


@app.command()
def highlight(
    pdf: Path,
    extraction: Path = typer.Argument(..., help="Path to extracted.json from `smpr extract`"),
    selections: Path = typer.Argument(..., help="Path to a JSON file with selections list"),
    output: Path = typer.Argument(..., help="Where to write the highlighted PDF"),
) -> None:
    """Apply colored highlights to a meet program PDF based on selections."""
    _setup_logging()
    if not pdf.exists():
        console.print(f"[red]File not found:[/] {pdf}")
        raise typer.Exit(1)

    extr = ExtractionResult.model_validate_json(extraction.read_text())
    raw_sel = json.loads(selections.read_text())
    sel_list = [Selection.model_validate(s) for s in raw_sel]

    count = highlight_pdf(pdf, output, extr, sel_list)
    console.print(f"[green]Wrote {count} highlight annotations to {output}[/]")


def _print_summary(result: ExtractionResult) -> None:
    table = Table(title="Extracted Swimmers")
    table.add_column("ID", style="dim")
    table.add_column("Name")
    table.add_column("Team")
    table.add_column("Conf", justify="right")
    for sw in result.swimmers[:20]:
        table.add_row(sw.id, sw.name, sw.team or "—", f"{sw.confidence:.2f}" if sw.confidence is not None else "—")
    if len(result.swimmers) > 20:
        table.add_row("…", f"and {len(result.swimmers) - 20} more swimmers", "", "")
    console.print(table)

    tt = Table(title="Extracted Teams")
    tt.add_column("ID", style="dim")
    tt.add_column("Team")
    tt.add_column("Swimmers", justify="right")
    for t in result.teams:
        tt.add_row(t.id, t.name, str(t.swimmer_count))
    console.print(tt)


if __name__ == "__main__":
    app()
