# PlaceURorder

[![Quality checks](https://github.com/Jithendra-coder/PlaceURorder/actions/workflows/quality.yml/badge.svg?branch=main)](https://github.com/Jithendra-coder/PlaceURorder/actions/workflows/quality.yml)

PlaceURorder is a restaurant ordering platform: a self-service kiosk, a counter point of sale, a kitchen display and a
merchant dashboard, built with Next.js and FastAPI on PostgreSQL.

**Live demo:** [tasty-bug-app.vercel.app](https://tasty-bug-app.vercel.app) opens the dashboard of Tasty Bug, a
fictional burger restaurant with 30 days of sample orders. The demo runs on its own database.

## Features

**Kiosk**
- Three layouts: side navigation, top navigation and category-first grid.
- Brand colours, logo, welcome screen, banners and promotions set from the dashboard.
- Dine-in and takeaway, with table selection and customer details.
- Payment by UPI QR, Stripe, Razorpay or at the counter, followed by an order status screen.

**Counter and kitchen**
- Cashier ordering that sends orders straight to the kitchen display, with a local queue that survives a lost connection.
- Kitchen queue from new to in preparation, ready and completed, with timers and alerts for new orders.

**Devices**
- Kiosks, counters and kitchen screens are paired with one-time codes and can be locked or disabled remotely.

**Dashboard**
- Menu: categories, products, modifiers, combos, prices and dietary tags.
- Availability: mark items out of stock or schedule them by time and day.
- Promotions: percentage, fixed amount and buy-one-get-one offers.
- Administration: locations, opening hours, tax, staff roles and an activity log.
- Reports: revenue by hour, top items, average order value and order volume.
- Ask AI: answers questions about the business's own figures and about using the product (optional, see below).

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4 |
| Backend | FastAPI, Python 3.11, Pydantic 2, Psycopg 3 |
| Database | PostgreSQL 16 (Supabase in production) |
| Authentication | Supabase Auth with HTTP-only session cookies |
| Optional services | Redis (shared rate limits and menu cache), SMTP, Pexels image search, Google Gemini |
| Tests | Pytest for the API, Playwright for the web app |

## Repository layout

```text
backend/              FastAPI application
  routers/            HTTP routes
  services/           Business logic and integrations
  migrations/         SQL migrations for the backend schema
  knowledge/          Product help guide used by Ask AI
  tests/              Pytest suite
  webhook_worker.py   Delivers queued integration webhooks
frontend/             Next.js application
  src/app/            Routes: dashboard, kiosk, order (QR), counter, kitchen, device, auth, setup
  src/features/       Feature modules
  src/components/     Shared components
  tests/              Playwright tests
supabase/migrations/  Migrations applied to the hosted Supabase project
docs/                 Production runbook and legal drafts
compose.yaml          Local stack: database, API, worker and frontend
```

## Running locally

### With containers

Requires Podman (or Docker) with a Compose provider. From the repository root:

```bash
podman compose up --build
```

The app opens at <http://localhost:3000> and the API at <http://localhost:8000>. The first start creates the database
schema. Data is kept in named volumes; `podman compose down -v` deletes it.

Sign-in uses Supabase Auth. Put `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` in a `.env` file at the repository root
before starting; without them the app runs but sign-in returns `503`. The Compose credentials are for local use only.

### Without containers

Requires Node.js 22, Python 3.11, and PostgreSQL 16 with the `pgvector` extension installed.

```bash
# Database
createdb placeurorder
psql -d placeurorder -f backend/postgres_schema.sql

# API (http://localhost:8000, API docs at /docs)
cd backend
python -m venv venv
venv/bin/pip install -r requirements-dev.txt     # Windows: venv\Scripts\pip
cp .env.example .env                              # then fill in the values
venv/bin/uvicorn main:app --reload

# Web app (http://localhost:3000), in a second terminal
cd frontend
npm ci
cp .env.example .env.local
npm run dev
```

See [backend/README.md](backend/README.md) for every backend setting.

## Tests and checks

```bash
cd backend && pytest                       # API tests
cd frontend && npm run typecheck && npm run lint && npm run build
cd frontend && npx playwright test         # end-to-end tests, needs the API running
```

`backend/tests/test_live_kiosk_workflow.py` runs a full order and Stripe payment against a real database. It is skipped
unless `RUN_LIVE_DB_TESTS=1` is set. Point it only at a disposable database. Stripe responses are simulated, so no card
is charged.

Every push and pull request to `main` runs the backend tests, the frontend type check, lint, style checks and a
production build in GitHub Actions.

## Deployment

[docs/PRODUCTION.md](docs/PRODUCTION.md) lists the required production settings, the database migrations to apply and
the findings of the security review. The API refuses to start in production when a required setting is missing or
unsafe.

## Ask AI and data sharing

Ask AI is optional and is enabled by setting `GEMINI_API_KEY` on the API. Questions about the business's own figures are
answered by the API from its database. Product-help questions and the Menu Growth Coach send the question, matching
passages from the help guide and, for the coach, aggregated sales figures to Google Gemini. Customer details and
individual orders are never sent. Without a key, Ask AI uses keyword search over the help guide and the coach returns
rule-based suggestions. Review Google's data-use terms before enabling it with real merchant data.

## Legal

The [Terms and Conditions](docs/legal/TERMS_AND_CONDITIONS.md) and [Privacy Notice](docs/legal/PRIVACY_POLICY.md) are
drafts. They are not in effect until the marked details are completed and reviewed by a lawyer.

## License

[MIT](LICENSE)
