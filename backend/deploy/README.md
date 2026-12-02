# Deploying the backend

Two recommended options. **Render** is the simplest if you've never deployed Python before. **Fly.io** is cheaper at scale and gives you more control.

## Pre-flight

- [ ] Supabase project created and `backend/supabase/schema.sql` has been run.
- [ ] `originals` and `highlighted` storage buckets exist in Supabase (private).
- [ ] Stripe products + recurring prices created (one Monthly, one Annual). Copy each price's `price_...` ID — you'll need them as env vars.
- [ ] Anthropic API key with billing enabled.

## Option A — Render

1. Push this repo to GitHub.
2. In Render: **New → Web Service → Build from a repo**.
3. Point at this repo. Render auto-detects the `Dockerfile` under `backend/`.
4. **Root directory:** `backend`.
5. **Plan:** Starter ($7/mo) — the free tier sleeps and has a 60s timeout which will fail on long PDF extractions.
6. **Environment variables** (paste each from your `.env`):
   - `ANTHROPIC_API_KEY`
   - `SUPABASE_URL`
   - `SUPABASE_SERVICE_ROLE_KEY`
   - `SUPABASE_JWT_SECRET`
   - `STRIPE_SECRET_KEY`
   - `STRIPE_WEBHOOK_SECRET`         (fill after step 8)
   - `STRIPE_PRICE_MONTHLY`
   - `STRIPE_PRICE_ANNUAL`
   - `STRIPE_SUCCESS_URL`            (your Lovable app URL + `/billing/success`)
   - `STRIPE_CANCEL_URL`             (your Lovable app URL + `/billing/cancel`)
   - `STRIPE_PORTAL_RETURN_URL`      (your Lovable app URL + `/account`)
   - `PLAN_CAP_PROGRAMS_PER_MONTH=8`
   - `FREE_CAP_PROGRAMS_PER_MONTH=1`
7. Deploy. Confirm `https://<your-service>.onrender.com/health` returns `{"status":"ok"}`.
8. In **Stripe → Developers → Webhooks → Add endpoint**:
   - URL: `https://<your-service>.onrender.com/stripe/webhook`
   - Events: `checkout.session.completed`, `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted`, `invoice.paid`.
   - Copy the signing secret (`whsec_...`) into Render as `STRIPE_WEBHOOK_SECRET` and redeploy.

## Option B — Fly.io

```bash
cd backend
flyctl launch --no-deploy --copy-config        # creates fly.toml
flyctl secrets set \
    ANTHROPIC_API_KEY=... \
    SUPABASE_URL=... \
    SUPABASE_SERVICE_ROLE_KEY=... \
    SUPABASE_JWT_SECRET=... \
    STRIPE_SECRET_KEY=... \
    STRIPE_PRICE_MONTHLY=price_... \
    STRIPE_PRICE_ANNUAL=price_... \
    STRIPE_SUCCESS_URL=https://.../billing/success \
    STRIPE_CANCEL_URL=https://.../billing/cancel \
    STRIPE_PORTAL_RETURN_URL=https://.../account
flyctl deploy
# After deploy, set the Stripe webhook URL in Stripe dashboard, then:
flyctl secrets set STRIPE_WEBHOOK_SECRET=whsec_...
```

Recommended `fly.toml` snippet (machines):

```toml
app = "swim-meet-program-reader"
primary_region = "ord"

[build]
  dockerfile = "Dockerfile"

[http_service]
  internal_port = 8000
  force_https = true
  auto_stop_machines = true
  auto_start_machines = true
  min_machines_running = 0

[[vm]]
  cpu_kind = "shared"
  cpus = 1
  memory_mb = 512
```

## Smoke test (after deploy, either provider)

```bash
# Should be 200 with {"status":"ok"}
curl https://<your-service>/health

# Triggers the auth dependency — should be 401
curl -X POST https://<your-service>/me
```

Then run a real upload from the Lovable app to confirm end-to-end.

## CORS

`backend/app/main.py` currently sets `allow_origins=["*"]` for fast iteration. **Before launching publicly,** edit that to your Lovable domain only:

```python
allow_origins=["https://<your-lovable-app>.lovable.app", "https://yourdomain.com"]
```
