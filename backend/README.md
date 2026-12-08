# PlaceURorder API

FastAPI service behind the PlaceURorder web app. It owns the database, authentication sessions, payments, device
pairing and the webhook queue.

## Setup

Requires Python 3.11 and PostgreSQL 16 with `pgvector`. From this directory:

```bash
python -m venv venv
venv/bin/pip install -r requirements-dev.txt      # Windows: venv\Scripts\pip
cp .env.example .env
venv/bin/uvicorn main:app --reload
```

The API listens on <http://localhost:8000>. Interactive API docs are at `/docs` outside production.

The root `compose.yaml` starts the API together with a local database, the webhook worker and the frontend; see the
main [README](../README.md).

## Configuration

All settings are environment variables, listed with their defaults in [.env.example](.env.example). The ones you
need to change:

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | PostgreSQL connection string. For Supabase, copy it from Dashboard > Connect. |
| `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` | Supabase project used for sign-in and image storage. |
| `JWT_SECRET` | At least 32 random characters. |
| `ALLOWED_ORIGINS` | Comma-separated browser origins allowed to call the API. |
| `FRONTEND_BASE_URL` | Public app URL, used in emails and QR links. |
| `PAYMENT_EXPIRY_CRON_SECRET` | Secret for the payment-expiry maintenance endpoint. |
| `REDIS_URL` | Shared rate limits and menu cache. Required in production. |
| `SMTP_*` | Outgoing email. Without it, email is not sent. |
| `STRIPE_*`, `RAZORPAY_*`, `PAYTM_*` | Payment providers. Leave empty to disable a provider. |
| `PEXELS_API_KEY` | Optional stock image search in the menu editor. |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Optional Ask AI answer generation. |

Keep every secret in the git-ignored `.env` file locally and in the hosting provider's secret store in production.
None of these values may be exposed through a `NEXT_PUBLIC_*` variable.

With `ENVIRONMENT=production` the API checks these settings at start-up and refuses to run when one is missing or
unsafe. [docs/PRODUCTION.md](../docs/PRODUCTION.md) lists the rules.

## Database

- `postgres_schema.sql` creates the full schema on an empty database. Compose uses it on first start.
- `migrations/` holds dated SQL changes. Apply them in file-name order to an existing database.
- `../supabase/migrations/` holds the migrations applied to the hosted Supabase project.

On Vercel or another serverless host, use the Supabase transaction pooler (port `6543`). Prepared statements are
disabled so the pooler works.

## Background jobs

- `webhook_worker.py` delivers queued integration webhooks. Run it as a long-lived process next to the API:
  `python webhook_worker.py`. It backs off and retries when the database is unavailable.
- `POST /api/maintenance/payments/expire-pending` cancels online payments that were never completed. Call it every
  few minutes from a scheduler with the `X-Maintenance-Secret` header set to `PAYMENT_EXPIRY_CRON_SECRET`.

## Ask AI

Questions about a business's own figures are answered from the database with role checks. Product-help questions
search `knowledge/placeurorder-help-policy.md`. After changing that guide, rebuild its search index:

```bash
python index_assistant_knowledge.py
```

With `GEMINI_API_KEY` set, the question and matching guide passages, and for the Menu Growth Coach aggregated sales
figures, are sent to Google Gemini. Customer details and individual orders are not sent. Without a key the API falls
back to keyword search and rule-based suggestions.

## Authentication

The browser receives an HTTP-only session cookie on sign-in; the Supabase refresh token is kept in a separate
HTTP-only cookie. In Supabase Auth, set the Site URL to the deployed app and allow its `/auth/sign-up` and
`/auth/reset-password` pages as redirect URLs (plus `http://localhost:3000` for development).

## Tests

```bash
pytest
```

Tests that need a real database are skipped unless `RUN_LIVE_DB_TESTS=1` is set. Use a disposable database for them.
