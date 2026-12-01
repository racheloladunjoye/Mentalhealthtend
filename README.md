# Tend — wellbeing, connected

A working MVP of a mental-wellbeing platform: check-ins, an encrypted journal, an AI companion with layered safety, an interactive toolkit, goals & programmes, and honest insights.

- Product strategy & PRD → [docs/PRD.md](docs/PRD.md)
- Brand & design system → [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md)
- Architecture, security & launch plan → [docs/ARCHITECTURE_AND_LAUNCH.md](docs/ARCHITECTURE_AND_LAUNCH.md)

## Run it

Requires Python 3.11+ (built on 3.14).

```bash
python3 -m venv .venv && .venv/bin/pip install --only-binary=:all: -r requirements.txt
```

```bash
.venv/bin/uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000 and create an account.

Optional demo account with four weeks of illustrative history (development only):

```bash
.venv/bin/python -m scripts.seed_demo
```

Login: `demo@tend.test` / `demo-account-only-123`.

Tests (20, covering journeys, permissions, CSRF, encryption at rest, safety screening, GDPR export/deletion):

```bash
.venv/bin/pip install --only-binary=:all: pytest httpx && .venv/bin/python -m pytest -q
```

## Share a live demo (Render)

The repo includes [render.yaml](render.yaml). On render.com: **New → Blueprint**, pick this repository, then **Apply**. It runs in *prototype demo mode*: a banner asks visitors not to enter real personal information, and a demo account (`demo@tend.test` / `demo-account-only-123`) is created automatically. On the free plan the database resets on every restart, and the site sleeps when idle, so the first visit takes up to a minute. To enable the AI companion, add `ANTHROPIC_API_KEY` in the service's Environment settings.

## Configuration

See [.env.example](.env.example).

| Variable | Needed for | Notes |
|---|---|---|
| `ANTHROPIC_API_KEY` | AI companion | Without it the companion says plainly that it isn't connected; messages are still saved and crisis resources still appear. |
| `TEND_ENCRYPTION_KEY` | Field encryption | In development a key is auto-generated into `data/.dev_encryption_key`. **Required** when `TEND_ENV=production`. Losing it makes encrypted content unreadable. |
| `TEND_ENV` | Production hardening | `production` → Secure cookies, HSTS, refuses dev key. |
| `TEND_MODEL` | Companion model | Defaults to `claude-opus-5-5`. |

## What's real vs. an integration point

| Real & persisted | Integration point (not faked) |
|---|---|
| Accounts, scrypt passwords, server sessions, CSRF, rate limiting | Email verification & password reset → needs an email provider (Postmark/SES) |
| Check-ins, journal (5 types), goals, programmes, tool sessions, memories | Payments → Stripe Checkout + webhook setting `users.plan`; plans page states billing isn't connected |
| Field-level encryption, export, deletion, chat retention | Push/email reminders |
| Deterministic crisis screening + region-specific resources | Clinical review of patterns & content (process, not code) |
| Claude companion via server-side streaming (needs API key) | Postgres for production (schema is portable) |

## Project layout

```
app/
  main.py          routes, middleware (auth, CSRF/origin checks, security headers)
  security.py      scrypt hashing, sessions, Fernet encryption, rate limiting
  safety.py        crisis pattern screening, regional resources
  companion.py     Claude integration: system prompt, context, streaming, errors
  insights.py      summaries, tag–mood patterns, explainable recommendations
  content.py       focus areas, prompts, tools, programmes, plan entitlements
  db.py            schema + SQLite access
  templates/       Jinja pages (server-rendered, works without JS)
  static/          design system CSS, progressive-enhancement JS
scripts/seed_demo.py
tests/test_app.py
```
