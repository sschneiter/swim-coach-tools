# Swim Meet Program Reader — Backend

Python FastAPI service that handles the heavy lifting: extracting swimmer/team names from meet program PDFs (PyMuPDF + Claude Opus 4.7) and writing colored highlight annotations back onto the PDF.

The frontend lives in **Lovable** — see `../docs/lovable-spec.md` (to be written) for the spec to paste into Lovable.

## Setup

Requires Python 3.11+ and [uv](https://github.com/astral-sh/uv) (recommended) or pip.

```bash
cd backend
uv venv
source .venv/bin/activate
uv pip install -e ".[dev]"
cp .env.example .env
# fill in ANTHROPIC_API_KEY at minimum to test extraction
```

## CLI (run before bothering with the API)

The CLI is the fastest way to validate the PDF pipeline on a real meet program:

```bash
# Extract swimmers + teams to JSON
smpr extract path/to/meet.pdf > extracted.json

# Highlight a selection (see selections.example.json for the shape)
smpr highlight path/to/meet.pdf selections.json out.pdf
```

`selections.json` looks like:
```json
[
  { "kind": "swimmer", "id": "s_3",  "color": "#F48FB1" },
  { "kind": "team",    "id": "t_1",  "color": "#90CAF9" }
]
```
(Use IDs from the `extracted.json` output.)

## v1: smart find, then highlight (current)

No AI and no API key needed. Python reads each page's words with positions, splits
columns, groups rows, then matches typed names (any order, truncated, wrapped, relay
legs) and paints whole rows in each selection's color.

- Engine: `app/services/layout.py` (columns/rows), `app/services/finder.py` (matching,
  relays, records, suggestions), `app/services/painter.py` (baked highlights)
- Routes: `app/routes/v1.py` — `POST /v1/upload`, `POST /v1/highlight`, `GET /v1/result/{id}`
- UI: `http://localhost:8000/` (the old Claude-based UI is at `/legacy`)
- Tests: `pytest tests/test_v1.py`
- Scoring across every fixture program: `python tests/eval_v1.py [--png OUTDIR]`

## Local test UI (legacy, Claude-based)

The fastest way to play with the whole pipeline — **no Supabase, Stripe, or Lovable required**:

```bash
uvicorn app.main:app --reload --port 8000
```

Open **http://localhost:8000** in your browser. You get a self-contained single-page app that does upload → AI extraction → multi-color selection → download. All it needs in `.env` is `ANTHROPIC_API_KEY`.

This is served by the backend at `/` from `app/static/index.html` and uses two no-auth routes (`/local/extract`, `/local/highlight`) that keep sessions in memory.

## Production API endpoints

For the Lovable-hosted frontend:

- `POST /extract` — `{ pdf_url, program_id }` → `{ swimmers, teams }`
- `POST /highlight` — `{ program_id, selections }` → `{ highlighted_pdf_url, annotation_count }`
- `GET  /me` — current user's plan + usage
- `POST /billing/checkout` — `{ plan: "monthly"|"annual" }` → `{ url }`
- `POST /billing/portal` — `{}` → `{ url }`
- `POST /stripe/webhook` — Stripe → updates `profiles` table

All except `/stripe/webhook` require `Authorization: Bearer <supabase JWT>`.

## Tests

```bash
pytest
```

Drop sample meet PDFs into `tests/fixtures/` — they're gitignored by default (see project root `.gitignore`).
