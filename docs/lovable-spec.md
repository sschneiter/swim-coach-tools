# Lovable Spec — Swim Meet Program Highlighter

**How to use this:** copy everything below the `─── PASTE INTO LOVABLE ───` marker into a new Lovable project's chat. Lovable will scaffold the React + Tailwind + Supabase frontend. The Python backend is built separately (`../backend/`) — this spec assumes it's running and reachable at a base URL.

---

─── PASTE INTO LOVABLE ───

Build a **mobile-first React + TypeScript web app** called **Highlight My Heat** for parents and coaches at swim/track meets. The user uploads a meet program PDF, an AI backend extracts every swimmer and team, the user picks who matters to them (with a **different highlight color per swimmer/team**), and downloads a printable PDF with multi-color highlights.

The backend (Python FastAPI) is already built and lives at `VITE_API_BASE_URL` (env var). The frontend talks to it via authenticated `fetch` calls.

## Stack

- **React 18 + Vite + TypeScript**
- **Tailwind CSS** for styling — mobile-first, large tap targets, no hover-only interactions
- **shadcn/ui** components where useful (Button, Card, Input, Tabs, Sheet/Drawer)
- **Supabase JS** (`@supabase/supabase-js`) for auth + storage uploads
- **React Router** for navigation
- **lucide-react** for icons

## Env vars (Lovable should add these to the project)

```
VITE_SUPABASE_URL          (Supabase project URL)
VITE_SUPABASE_ANON_KEY     (Supabase anon/public key)
VITE_API_BASE_URL          (URL of the Python FastAPI backend, e.g. https://api.example.com)
VITE_ORIGINALS_BUCKET      (default: "originals")
```

## Pages / routes

1. `/` — **Landing**
   - Headline: "Find your kid in the meet program in 30 seconds."
   - 3-step explanation: Upload → Pick swimmers (with colors!) → Print.
   - Primary CTA: "Try it free — 1 program/month."
   - Sign-in/sign-up CTA in the top-right.
   - Subtle visual: an example program page with three different-colored highlights showing on swimmer names.

2. `/auth` — **Sign in / sign up**
   - Single form. Email magic link + "Sign in with Google" button (use Supabase OAuth).
   - On successful auth, redirect to `/dashboard`.

3. `/dashboard` — **Programs list** (auth required)
   - Header: avatar + email + "Account" link + sign-out.
   - Usage line: "You've used **X / Y** programs this month. Resets on **Month Day**." (X = `usage_this_month`, Y = `plan_cap`, fetched from `/me`.)
   - Big CTA: **"Upload a meet program"** (opens `/upload`).
   - Below: list of past programs (cards) with thumbnail (first-page render or generic PDF icon), upload date, status, and "Open" button → `/program/:id`.
   - Empty state: "No programs yet. Upload your first one to try it."

4. `/upload` — **Upload flow**
   - Drag-drop zone OR "Tap to choose file" button. Accept only `application/pdf`. Max 50 MB; client-side validate.
   - On selection:
     a. Insert a `programs` row via Supabase JS: `{ user_id, original_pdf_path: '<user_id>/<uuid>.pdf', status: 'extracting' }`. Capture the returned `id`.
     b. Upload the PDF to the `originals` bucket at the same path.
     c. Get a 1-hour signed URL via `supabase.storage.from('originals').createSignedUrl(path, 3600)`.
     d. POST to `${VITE_API_BASE_URL}/extract` with `{ pdf_url, program_id }` and `Authorization: Bearer ${session.access_token}`.
     e. While waiting, show a progress UI: "Reading your program… this usually takes 15–60 seconds." Use a determinate-looking but animated bar (it'll feel faster).
   - On success → navigate to `/program/:id/select`.
   - On error → friendly message + retry button.

5. `/program/:id/select` — **Selection screen** (the heart of the app)
   - Tabs: **Swimmers** | **Teams**. Default: Swimmers.
   - Search box (sticky to top on mobile) — filters both tabs.
   - Each row:
     - Left: checkbox (large, 44px tap target).
     - Middle: name (and team name in dim text for swimmers).
     - Right: a circular **color swatch** showing the currently assigned color. Tapping the swatch opens a color picker popover with 6 preset colors + a custom hex input.
   - **Preset colors:**
     - Yellow `#FFEB3B`
     - Green  `#A5D6A7`
     - Pink   `#F48FB1`
     - Blue   `#90CAF9`
     - Orange `#FFCC80`
     - Purple `#CE93D8`
   - **Default color** for any newly checked row: Yellow.
   - **Team selection behavior:** when a team is checked, all swimmers on that team auto-check with the team's color. If the user later changes an individual swimmer's color, that override sticks (the backend resolves "swimmer color wins over team color").
   - Floating bottom bar (mobile): "**N selected** — Generate highlighted PDF →" button.
   - Bottom bar action: POST to `${VITE_API_BASE_URL}/highlight` with `{ program_id, selections: [{ kind, id, color }] }`. On success, navigate to `/program/:id/preview`.

6. `/program/:id/preview` — **Preview + download**
   - Inline PDF viewer (use `<object>` or `react-pdf`). On mobile this just shows page 1 as a preview with a "View full PDF" button that opens it in a new tab.
   - Big buttons: **Download** (anchor with `download` attribute on the signed URL) and **Print** (`window.print()` after loading in iframe, OR just open in a new tab — the user can print from there).
   - Secondary action: "Back to selections" → `/program/:id/select`.

7. `/account` — **Subscription / settings**
   - Plan card: "Current plan: **Free**. 1 program/month."
   - Upgrade buttons: **Monthly $X/mo** and **Annual $Y/yr (save ~17%)**. Each calls `POST ${VITE_API_BASE_URL}/billing/checkout` with `{ plan }` and redirects to the returned `url`.
   - If user already has a paid plan: show "Manage subscription" button calling `POST /billing/portal` and redirecting to the returned `url`.
   - Sign-out button.

## Data model (Supabase tables — already created by `backend/supabase/schema.sql`)

The frontend only reads/writes:
- `programs` (insert on upload, select by user, update — though most updates come from the backend).
- `selections` (optional — persist for re-highlight; for MVP can skip and just send selections on each /highlight call).

Use `supabase.from('programs').select(...)` etc. RLS will enforce row ownership.

## API contracts (Python backend)

All authenticated requests include `Authorization: Bearer ${supabase_session.access_token}`.

- `POST /extract` → `{ pdf_url: string, program_id: string }` → `{ swimmers: Swimmer[], teams: Team[] }`
- `POST /highlight` → `{ program_id: string, selections: Selection[] }` → `{ highlighted_pdf_url: string, annotation_count: number }`
- `POST /billing/checkout` → `{ plan: "monthly" | "annual" }` → `{ url: string }`
- `POST /billing/portal` → `{}` → `{ url: string }`

```ts
type Swimmer = { id: string; name: string; team: string | null; confidence: number | null };
type Team    = { id: string; name: string; swimmer_count: number };
type Selection = {
  kind: "swimmer" | "team";
  id: string;
  color: string; // "#RRGGBB"
};
```

## Mobile UX requirements

- **Single-column layouts.** Do not use multi-column lists on mobile.
- **Tap targets ≥ 44×44 px.** Checkboxes and color swatches both.
- **No hover-only affordances.** Show states on tap.
- **Bottom-fixed action bars** for primary actions on long screens (selection page).
- **Page transitions:** instant — no slow animations.
- **Safe area insets:** account for the iOS bottom bar (`pb-[env(safe-area-inset-bottom)]`).

## Visual style

- Clean, friendly, slightly playful — the audience is parents, not enterprise.
- Primary color: deep blue (`#1E40AF`).
- Highlight examples in the UI should always show **multiple colors** to telegraph the multi-color feature.
- Typography: Inter or system font, 16px base, generous line-height.
- Rounded corners (`rounded-xl`), soft shadows (`shadow-sm` / `shadow-md`), no skeuomorphism.

## What NOT to build (out of scope)

- OCR for scanned programs — we assume text-based PDFs from Hy-Tek/Meet Manager.
- Annotation types beyond colored highlights (no underlines, no comments).
- Team accounts / shared programs — single-user accounts only.
- Native mobile apps.

## After scaffolding

Once Lovable has the frontend running, integrate the backend by:
1. Setting the `VITE_API_BASE_URL` env var to the deployed Python service URL.
2. Confirming Supabase project URL/anon key match the same project that ran `backend/supabase/schema.sql`.
3. Doing one full end-to-end test: sign up → upload → select → highlight → download.

─── END PASTE ───

## Integration tips for Steve (not for Lovable)

- **Auth tokens:** `supabase.auth.getSession()` returns the current session; pull `session?.access_token` for the `Authorization` header. Re-fetch on token refresh.
- **CORS:** the backend currently allows `*` for dev. Before going live, edit `backend/app/main.py` and replace `allow_origins=["*"]` with your Lovable domain.
- **Long extractions:** the `/extract` call can take 15–60s. Make sure your hosting timeout (Render: default 60s for free, 300s for paid; Fly: configurable) is long enough.
- **If Lovable does something wrong:** copy the error message and paste it into Claude Code here — I'll tell you what to ask Lovable to change.
