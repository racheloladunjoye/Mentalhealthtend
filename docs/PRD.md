# Tend — Product Strategy & PRD (v0.1, MVP)

> *Tend: a calmer relationship with your own mind.*

## 1. Concept

Tend is a connected wellbeing companion for adults. Most products in this space do **one** thing — meditation audio, mood logging, a chatbot, or a journal — and leave the user to join the dots. Tend's core idea is that **every action feeds understanding**: a check-in shapes today's suggestions, a journal entry can become a conversation, a conversation can end in a two-minute exercise, and all of it rolls up into gentle, honest insight about what tends to help *you*.

It is explicitly **not** a clinical product. It does not diagnose, treat, or replace professional care, and it says so plainly and kindly.

### Name options
| Name | Why | Risk |
|---|---|---|
| **Tend** (recommended) | Verb of care — tending a garden, tending to yourself. Short, calm, non-clinical, works internationally. | Common word; needs a distinctive mark and likely a modifier for domains (`tend.app`, `withtend.com`). |
| Kindling | Small sparks of progress. | Fire metaphor may read as "burnout". |
| Stillwater | Calm, reflective. | Feels passive; meditation-only connotations. |
| Hearth | Warmth, home. | Crowded name space. |

Trademark and domain availability must be checked by a professional before committing.

### Brand positioning
For adults who want to feel steadier and understand themselves better, Tend is the wellbeing companion that connects reflection, tools and gentle AI support into one private space — unlike single-purpose apps, it learns what helps *you* without ever pretending to be your therapist.

**Personality:** warm, grounded, intelligent, unhurried. Never saccharine, never clinical, never preachy.

## 2. Audience

Primary (MVP): adults 18–40 in the UK managing everyday stress, low mood, anxiety, burnout, loneliness, low confidence — plus "curious self-improvers" who are fine but want to understand themselves.

Personas:
1. **Amara, 24, postgraduate** — exam and money stress, overthinks at night, sceptical of "wellness" fluff. Wants something private and useful in 3 minutes.
2. **Dan, 37, team lead** — creeping burnout, doesn't talk about feelings, would never book therapy "for this". Needs low-friction, non-judgemental structure.
3. **Priya, 31, self-improver** — journals already, wants patterns and a thinking partner.

Out of scope: under-18s (age gate at signup), acute crisis care, clinical populations needing treatment.

## 3. Problems we solve
1. **Fragmentation** — mood in one app, journal in another, a chatbot elsewhere; no joined-up picture.
2. **Generic advice** — content libraries recommend the same thing to everyone.
3. **The 2am gap** — people want to think something through when no human is available, without being told they're "disordered".
4. **Trust deficit** — mental-health apps have a poor record on data sharing. Privacy is a feature, not a footnote.
5. **Drop-off** — streak guilt and gamification drive churn. We encourage, never shame.

## 4. Unique selling proposition
1. **Connected loop** — check-in → suggestion → tool/journal/companion → insight. Each surface knows about the others.
2. **A companion with boundaries** — supportive, reflective, transparent about being an AI, nudges toward real-world connection, and remembers **only what the user explicitly approves**, in a list they can edit.
3. **Honest insights** — "on days you tagged *poor sleep*, your average mood was lower" — always framed as patterns, never causes.
4. **Privacy by design** — journal and conversations encrypted at the field level; no ad trackers, no third-party fonts or analytics; no training on user content; one-click export and deletion.
5. **Kindness over streaks** — progress is measured in consistency and reflection, not punishment.

## 5. Competitor scan
*(From market knowledge as of late 2026; should be refreshed with primary research before fundraising.)*

| Product | Strength | Weakness / opening for Tend |
|---|---|---|
| Headspace / Calm | Brand, huge audio libraries, B2B deals | Content-first, little personalisation; AI added late; expensive |
| Wysa / Youper | CBT-informed AI chat, clinical positioning | Feels clinical/scripted; narrow beyond chat |
| Woebot | Early CBT chatbot credibility | Consumer app wound down — shows risk of pure-chat models |
| Daylio / How We Feel | Excellent low-friction mood logging | Little guidance on *what to do next* |
| Finch | Joyful, sticky self-care habits | Childlike tone alienates many adults |
| Rosebud / Stoic | AI-assisted journaling | Journaling only; weaker tools/programmes |
| Bearable | Deep symptom/correlation tracking | Dense UI; built for health tracking power users |

Opening: a **premium-feeling, adult, connected** experience combining the logging ease of Daylio, the reflection depth of AI journaling, and the practicality of a toolkit — with stronger privacy than any of them.

## 6. MVP scope (built in this repo)

| # | Feature | MVP behaviour |
|---|---|---|
| 1 | **Auth** | Email + password (scrypt), server sessions in HttpOnly cookies, CSRF protection, login rate limiting, 18+ age confirmation, explicit consent for processing wellbeing data (UK GDPR Art. 9). |
| 2 | **Onboarding** | 5 skippable steps: focus areas, goals, communication style, preferred activities, region (for crisis resources). Editable in Settings. No diagnosis questions. |
| 3 | **Dashboard** | Time-aware greeting, today's check-in (or summary), 14-day mood line, personalised suggestions, active goals, recent journal, one honest insight, companion entry point. |
| 4 | **Mood tracker** | Mood 1–5, emotions, stress 0–10, energy, tags/possible influences, note. History chart, 7/30-day summaries, tag–mood patterns with "not a cause" framing. |
| 5 | **Journal** | Free write, guided prompt, gratitude, thought record (CBT-style), daily reflection. Encrypted at rest. Search, edit, delete. |
| 6 | **AI companion** | Claude via server-side SDK, streamed. Deterministic crisis pre-screen *before* the model; region-aware resources; strict system prompt boundaries; user-approved memory; conversation retention controls; daily free-tier limit. Clear "not configured" state if no API key. |
| 7 | **Toolkit** | Interactive breathing (box, 4-7-8, extended exhale), 5-4-3-2-1 grounding, body scan, wind-down routine, self-talk reframe, worry postponement. Completions logged. |
| 7b | **What helps me** | Optional 0–10 stress rating before and after each exercise (skippable). Per-tool average change; "Works for you" when ≥2 sessions and ≥1 point average drop. Shown on Progress, Toolkit and each tool; proven tools are suggested first on hard days and shared with the companion. Framed as in-the-moment self-report, not lasting or causal effect. Also yields aggregate outcome evidence for B2B. |
| 8 | **Goals & programmes** | Personal goals with weekly targets and check-ins; 3 guided multi-day programmes (stress, confidence, sleep) with day-by-day progress. |
| 9 | **Progress** | Mood history, check-in consistency, exercises completed, goal consistency, programme progress, weekly summary. |
| 10 | **Privacy centre** | JSON export, account deletion, chat retention setting, memory editor, crisis resources page. |
| 10b | **Personality** | 50-item Big Five questionnaire (public-domain IPIP items), 10 per page. Results as spectrums with strengths, "worth knowing" and linked tools. Only trait scores stored (not answers); opt-in sharing with the companion; history, delete, export. Scores are self-relative, not population percentiles (norms = post-MVP). |
| 11 | **Plans** | Free vs Premium comparison with entitlement checks in code. **No payment processing** — Stripe integration point documented. |

### Deferred (post-MVP)
Native apps & push reminders · audio-guided meditations · magic-link/passkey & 2FA · monthly AI-written reflections (opt-in) · voice journaling · wearables/sleep import · additional languages/regions · B2B org admin dashboards (aggregate, k-anonymised only) · clinician hand-off directory · Stripe billing · human-reviewed safety escalation tooling.

## 7. Safety requirements
- Companion never claims to be human or a therapist, never diagnoses, never gives medication advice, discourages dependence, encourages real-world support.
- **Layer 1 (deterministic, pre-model):** pattern screening for suicide/self-harm, harm to others, abuse and medical emergency. On a hit the user sees region-specific crisis resources immediately, whether or not the AI is available.
- **Layer 2 (model):** system prompt with explicit crisis protocol.
- **Layer 3 (UI):** persistent "Need help now?" link on every page; crisis page reachable without login.
- Journal entries are also screened; a gentle resource banner appears on save.
- Safety events are recorded (type + timestamp only, no content) for aggregate review.
- **Before public launch:** clinical safety review (e.g. DCB0129-style hazard log), red-team the companion, partner with a crisis-line provider, legal review of all copy.

## 8. Privacy & compliance
- Lawful basis: explicit consent (Art. 9(2)(a)) for health-adjacent data, captured at signup and withdrawable (= account deletion).
- Data minimisation: no DOB, no gender, no diagnosis fields. Region is coarse (country).
- Field-level encryption (Fernet/AES) for journal text, mood notes, chat messages and memories; key held outside the database.
- No selling data; no third-party trackers; no training on user content. Claude API traffic is under Anthropic's commercial terms (no training on API data by default) — confirm DPA/ZDR before launch.
- User rights: export (Art. 15/20), erasure (Art. 17), rectification (edit everything).
- Production: Postgres with encryption at rest, TLS everywhere, UK/EU hosting, DPIA completed before launch.

## 9. Business model
**Free:** mood tracking, journaling, core toolkit, 15 companion messages/day, 7-day insights, introductory programme.
**Premium (£7.99/mo or £59.99/yr, indicative):** expanded companion (150/day), full history insights, all programmes, extended journal types, custom goals without limit.
**B2B (year 2):** universities and employers buy seats; organisations only ever see aggregate, anonymised engagement — never individual data. This is a trust promise and a sales asset.

## 10. Success metrics
- **North star:** weekly "meaningful sessions" per active user (check-in + one of: tool, journal, companion reflection).
- Activation: % completing onboarding + first check-in within 24h (target 60%).
- Retention: D7 30%, D30 15% (above category median).
- Perceived value: in-app "did this help?" on tools/companion ≥ 70% positive.
- Wellbeing signal (opt-in, validated scale such as WEMWBS, licensed appropriately) at 0/4/8 weeks.
- Safety: 100% of crisis-pattern hits show resources; zero model outputs violating boundaries in red-team suite.
- Conversion free→premium 3–5%.

## 11. Go-to-market (initial)
1. UK university students: partner with student unions/wellbeing services for pilots (also the first B2B wedge).
2. Content-led SEO around practical tools ("box breathing", "how to stop overthinking at night") linking to the free toolkit, usable without signup.
3. Creator partnerships with credible, non-sensational mental-health educators.
4. Privacy as a marketing message — publish a plain-English data promise.
