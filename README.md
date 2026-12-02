# Swim Meet Program Reader

Mobile-friendly web app that lets parents upload a swim or track meet program PDF, automatically detects every swimmer and team using AI, lets them pick who matters to them (with a different highlight color per swimmer if they want), and returns a printable PDF with multi-color highlights.

## Repo layout

- `backend/` — Python FastAPI service (PDF extraction + highlighting + Stripe webhook). **You run this code.**
- `docs/` — Specs and integration notes, including the Lovable spec to paste into lovable.dev.
- `frontend/` — placeholder; the actual frontend lives in Lovable. Once it stabilizes, exported source can land here.

## Architecture

```
[ Browser ] → [ Lovable React app ] → [ Supabase (auth/db/storage) ]
                       │
                       ▼
              [ Python FastAPI ] → [ PyMuPDF + Claude Opus 4.7 ]
                       │
                       └→ [ Stripe (subscriptions) ]
```

See the approved implementation plan at `~/.claude/plans/i-want-to-make-functional-spark.md`.

## Quick start

1. **Backend first** — get the PDF pipeline working as a CLI: see `backend/README.md`.
2. **Supabase project** — run `backend/supabase/schema.sql` in the Supabase SQL editor.
3. **Lovable frontend** — paste `docs/lovable-spec.md` into Lovable.
4. **Stripe** — create Monthly and Annual recurring prices; copy IDs into `backend/.env`.
5. **Deploy backend** — Render or Fly.io (see `backend/deploy/`).
