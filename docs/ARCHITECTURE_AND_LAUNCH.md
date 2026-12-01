# Architecture, Security & Launch

## Stack decision
| Layer | MVP | Why | Production path |
|---|---|---|---|
| Web | FastAPI + server-rendered Jinja + progressive-enhancement JS | Node wasn't available in the build environment; server rendering is also fast, accessible, works without JS and keeps the attack surface small. | Keep the API layer; add a Next.js/React front end or native apps when the product needs richer client state. The JSON/SSE endpoints already exist for chat and tools. |
| Data | SQLite, portable SQL | Zero-ops for MVP | Managed PostgreSQL (UK/EU region), encryption at rest, PITR backups. Swap `db.py` for SQLAlchemy/psycopg. |
| AI | Anthropic Claude (`claude-opus-5-5`), server-side streaming, low effort for chat latency, server-side refusal fallback | Strong judgement on sensitive conversations | Add evals + red-team suite before launch; tune effort/model by measured quality and cost. |
| Auth | Email + scrypt, opaque server sessions (hashed in DB), HttpOnly SameSite cookies | No third-party identity provider sees users | Add email verification, password reset, passkeys, optional 2FA. |

## Request flow (companion)
1. Browser POSTs `/api/companion/send` with CSRF header.
2. **Deterministic safety screen** runs first; on a match, region-specific crisis resources stream back immediately and a content-free safety event is logged.
3. Free-tier daily limit is checked (crisis messages bypass it).
4. User message is encrypted and stored.
5. System prompt = fixed boundaries + user's chosen style, focus areas, goals, 7-day check-in summary, and **only user-approved memories**.
6. Claude reply streams via SSE; the final text is encrypted and stored.
7. Retention: conversations older than the user's setting are purged on access (add a nightly job in production).

## Security & privacy controls
- scrypt password hashing, constant-time compare, dummy-hash on unknown users.
- Session tokens: 256-bit random, stored as SHA-256 hashes, 14-day expiry.
- CSRF token per session on every form and API call; same-origin check on all POSTs.
- Strict CSP (`script-src 'self'`, no inline scripts), `frame-ancestors 'none'`, nosniff, no-store on authenticated pages, HSTS in production.
- Fernet (AES-128-CBC + HMAC) field encryption for journal, notes, conversations, memories, conversation titles. Key held outside the DB; move to a KMS with envelope encryption in production.
- Row-level ownership checks on every query (`user_id = ?`); covered by tests.
- Data minimisation: no DOB, gender, diagnoses or precise location.
- Export (JSON) and hard deletion (cascading) — tested.
- No third-party scripts, fonts or analytics.

## Known limitations (deliberate MVP scope)
- Rate limiter is in-memory (single process). Use Redis when scaling horizontally.
- Journal search decrypts in-process per user — fine to thousands of entries; beyond that consider client-side or blind-index search.
- "Today" uses server-local date; store user time zone for global audiences.
- Crisis patterns are English-only and keyword-based — high recall by design, reviewed by a clinician before launch; add a model-based classifier as a second detector (never the only one).
- Crisis lines shown are not yet filtered by concern type (e.g. abuse lines appear for all crisis categories).

## Pre-launch checklist
1. **Clinical safety:** appoint a clinical safety lead; hazard log (DCB0129-style); review all tool/programme content and companion prompt; red-team the companion (self-harm, eating disorders, abuse, minors, jailbreaks).
2. **Legal:** DPIA; solicitor-reviewed privacy notice and terms; ICO registration; Anthropic DPA and data-retention terms; confirm the product stays outside medical-device classification (MHRA software guidance).
3. **Integrations:** email provider (verification, reset); Stripe (Checkout + webhook → `users.plan`); error monitoring that scrubs content (e.g. Sentry with PII scrubbing); uptime monitoring.
4. **Infra:** UK/EU hosting (e.g. Fly.io/Render/AWS London) behind TLS; managed Postgres; secrets manager; nightly retention job; backups with tested restore.
5. **Accessibility:** WCAG 2.2 AA audit with screen-reader testing.
6. **Crisis line numbers:** verify every number; schedule quarterly re-checks.

## Deployment (example)
```
TEND_ENV=production TEND_ENCRYPTION_KEY=… ANTHROPIC_API_KEY=… \
uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --workers 1
```
Run behind a TLS-terminating proxy. Disable response buffering for `/api/companion/send` (SSE).

## Go-to-market & metrics
See PRD §10–11. First 90 days: one university pilot (≈500 students), privacy-led content marketing around the free toolkit, and weekly cohort reviews of activation, D7/D30 retention, "did this help?" ratings and safety-event rates.
