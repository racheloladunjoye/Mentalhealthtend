"""Tend — web application entry point (FastAPI, server-rendered)."""
import json
import os
import re
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import companion, content, db, insights, personality, safety, security
from .security import decrypt, encrypt

BASE = Path(__file__).resolve().parent
@asynccontextmanager
async def lifespan(_app):
    db.init_db()
    if DEMO_MODE:
        from scripts.seed_demo import ensure_demo
        ensure_demo()
    yield


# Hosted prototype: shows a "don't enter real personal information" banner and
# provides a ready-made demo account.
DEMO_MODE = bool(os.environ.get("TEND_DEMO_MODE"))


app = FastAPI(title="Tend", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")
templates.env.globals.update(content=content, regions=safety.REGIONS, companion_ready=companion.is_configured, personality=personality,
                             demo_mode=DEMO_MODE)
templates.env.filters["fromjson"] = json.loads
templates.env.filters["decrypt"] = decrypt


def _nice_date(s: str) -> str:
    try:
        d = datetime.fromisoformat(s[:19])
    except ValueError:
        return s
    return d.strftime("%a %-d %b") if d.year == date.today().year else d.strftime("%-d %b %Y")


templates.env.filters["nicedate"] = _nice_date

PUBLIC_PATHS = {"/", "/login", "/register", "/help", "/privacy", "/terms"}


# ------------------------------------------------------------------ middleware
@app.middleware("http")
async def auth_and_headers(request: Request, call_next):
    request.state.user = security.session_for(request.cookies.get(security.SESSION_COOKIE))
    path = request.url.path

    if request.method == "POST":
        # Same-origin check for every state-changing request.
        origin = request.headers.get("origin") or request.headers.get("referer")
        if origin and urlparse(origin).netloc != request.url.netloc:
            return Response("Cross-site request blocked", status_code=403)

    if not path.startswith("/static") and path not in PUBLIC_PATHS and request.state.user is None:
        if path.startswith("/api/"):
            return JSONResponse({"error": "Not signed in"}, status_code=401)
        return RedirectResponse("/login", status_code=303)

    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; style-src-attr 'unsafe-inline'; "
        "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'")
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if security.ENV == "production":
        response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
    if request.state.user is not None:
        response.headers["Cache-Control"] = "no-store"
    return response


async def form_with_csrf(request: Request) -> dict:
    form = await request.form()
    user = request.state.user
    if user is not None and form.get("csrf") != user["csrf"]:
        raise HTTPException(403, "Your session expired. Please go back and try again.")
    return form


def check_api_csrf(request: Request):
    if request.headers.get("x-csrf-token") != request.state.user["csrf"]:
        raise HTTPException(403, "Invalid CSRF token")


def render(request: Request, name: str, status_code: int = 200, **ctx):
    user = request.state.user
    ctx.update(request=request, user=user, csrf=user["csrf"] if user else "",
               crisis=safety.resources_for(user["region"] if user else "GB"),
               nav=request.url.path.split("/")[1] or "home")
    return templates.TemplateResponse(request, name, ctx, status_code=status_code)


def redirect(url: str):
    return RedirectResponse(url, status_code=303)


def uid(request: Request) -> int:
    return request.state.user["id"]


def plan(request: Request) -> dict:
    return content.PLANS.get(request.state.user["plan"], content.PLANS["free"])


# ----------------------------------------------------------------- public pages
@app.get("/", response_class=HTMLResponse)
def landing(request: Request):
    if request.state.user:
        return redirect("/dashboard" if request.state.user["onboarded"] else "/onboarding")
    return render(request, "landing.html")


@app.get("/help", response_class=HTMLResponse)
def help_page(request: Request, region: str | None = None):
    r = region or (request.state.user["region"] if request.state.user else "GB")
    return render(request, "help.html", res=safety.resources_for(r), selected=r, all_resources={k: safety.resources_for(k) for k in safety.REGIONS})


@app.get("/privacy", response_class=HTMLResponse)
def privacy(request: Request):
    return render(request, "privacy.html")


@app.get("/terms", response_class=HTMLResponse)
def terms(request: Request):
    return render(request, "terms.html")


# ------------------------------------------------------------------------ auth
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@app.get("/register", response_class=HTMLResponse)
def register_form(request: Request):
    if request.state.user:
        return redirect("/dashboard")
    return render(request, "auth.html", mode="register", errors=[], values={})


@app.post("/register")
async def register(request: Request):
    form = await request.form()
    email = (form.get("email") or "").strip().lower()
    name = (form.get("name") or "").strip()[:40]
    pw = form.get("password") or ""
    errors = []
    if security.rate_limited(f"reg:{request.client.host}", 10, 3600):
        errors.append("Too many attempts. Please try again later.")
    if not EMAIL_RE.match(email):
        errors.append("Please enter a valid email address.")
    if not name:
        errors.append("Please tell us what to call you.")
    if (p := security.password_problems(pw)):
        errors.append(p)
    if form.get("age") != "on":
        errors.append("Tend is for adults aged 18 and over.")
    if form.get("consent_terms") != "on":
        errors.append("Please accept the terms and privacy notice.")
    if form.get("consent_wellbeing") != "on":
        errors.append("We need your explicit consent to store wellbeing information — without it Tend can't work.")
    if not errors and db.one("SELECT 1 FROM users WHERE email=?", (email,)):
        errors.append("An account with that email already exists. Try signing in.")
    if errors:
        return render(request, "auth.html", status_code=400, mode="register", errors=errors, values={"email": email, "name": name})
    now = security.now_iso()
    user_id = db.run("INSERT INTO users (email, password_hash, display_name, consent_wellbeing_at, consent_terms_at) VALUES (?,?,?,?,?)",
                     (email, security.hash_password(pw), name, now, now))
    resp = redirect("/onboarding")
    resp.set_cookie(security.SESSION_COOKIE, security.create_session(user_id), **security.cookie_kwargs())
    return resp


@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    if request.state.user:
        return redirect("/dashboard")
    return render(request, "auth.html", mode="login", errors=[], values={})


@app.post("/login")
async def login(request: Request):
    form = await request.form()
    email = (form.get("email") or "").strip().lower()
    pw = form.get("password") or ""
    if security.rate_limited(f"login:{request.client.host}", 20, 900) or security.rate_limited(f"login:{email}", 8, 900):
        return render(request, "auth.html", status_code=429, mode="login", errors=["Too many attempts. Please wait a few minutes."], values={"email": email})
    user = db.one("SELECT * FROM users WHERE email=?", (email,))
    ok = security.verify_password(pw, user["password_hash"] if user else security._DUMMY)
    if not user or not ok:
        return render(request, "auth.html", status_code=400, mode="login", errors=["That email and password don't match."], values={"email": email})
    resp = redirect("/dashboard" if user["onboarded"] else "/onboarding")
    resp.set_cookie(security.SESSION_COOKIE, security.create_session(user["id"]), **security.cookie_kwargs())
    return resp


@app.post("/logout")
async def logout(request: Request):
    await form_with_csrf(request)
    security.destroy_session(request.cookies.get(security.SESSION_COOKIE))
    resp = redirect("/")
    resp.delete_cookie(security.SESSION_COOKIE, path="/")
    return resp


# ------------------------------------------------------------------ onboarding
@app.get("/onboarding", response_class=HTMLResponse)
def onboarding(request: Request):
    return render(request, "onboarding.html")


def _pick(form, key, allowed) -> list[str]:
    return [v for v in form.getlist(key) if v in allowed]


@app.post("/onboarding")
async def onboarding_save(request: Request):
    form = await form_with_csrf(request)
    goals = [g.strip()[:120] for g in (form.get("goals") or "").split("\n") if g.strip()][:5]
    style = form.get("comm_style") if form.get("comm_style") in content.COMM_STYLES else "warm"
    region = form.get("region") if form.get("region") in safety.REGIONS else "GB"
    db.run("UPDATE users SET focus_areas=?, goals_text=?, comm_style=?, activities=?, region=?, onboarded=1 WHERE id=?",
           (json.dumps(_pick(form, "focus", content.FOCUS_AREAS)), json.dumps(goals), style,
            json.dumps(_pick(form, "activities", content.ACTIVITIES)), region, uid(request)))
    # Turn stated goals into trackable goals (user can edit/remove).
    for g in goals[:3]:
        db.run("INSERT INTO goals (user_id, title, weekly_target) VALUES (?,?,3)", (uid(request), g))
    return redirect("/dashboard?welcome=1")


# ------------------------------------------------------------------- dashboard
@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    user = request.state.user
    if not user["onboarded"]:
        return redirect("/onboarding")
    u = user["id"]
    today_entry = db.one("SELECT * FROM mood_entries WHERE user_id=? AND day=? ORDER BY id DESC", (u, insights.today()))
    journal = db.all_("SELECT * FROM journal_entries WHERE user_id=? ORDER BY created_at DESC LIMIT 3", (u,))
    hour = datetime.now().hour
    greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    enrol = db.all_("SELECT * FROM programme_enrolments WHERE user_id=?", (u,))
    return render(request, "dashboard.html", greeting=greeting, today_entry=today_entry,
                  series=insights.daily_series(u, 14), recs=insights.recommendations(user),
                  goals=insights.goal_progress(u), journal=journal, insight=insights.one_insight(u),
                  week=insights.summary(u, 7), consistency=insights.consistency(u),
                  enrolments=[(content.PROGRAMMES_BY_SLUG[e["programme_slug"]], json.loads(e["completed_days"])) for e in enrol if e["programme_slug"] in content.PROGRAMMES_BY_SLUG],
                  suggested=insights.suggested_programme(user), welcome=request.query_params.get("welcome"),
                  persona=_latest_personality(u))


# ------------------------------------------------------------------------ mood
@app.get("/mood", response_class=HTMLResponse)
def mood_page(request: Request):
    u = uid(request)
    days = min(plan(request)["insight_days"], 30)
    entries = db.all_("SELECT * FROM mood_entries WHERE user_id=? ORDER BY day DESC, id DESC LIMIT 30", (u,))
    return render(request, "mood.html", entries=entries, series=insights.daily_series(u, days), days=days,
                  saved=request.query_params.get("saved"), support=request.query_params.get("support"))


def _int(v, lo, hi):
    try:
        n = int(v)
    except (TypeError, ValueError):
        return None
    return n if lo <= n <= hi else None


@app.post("/mood")
async def mood_save(request: Request):
    form = await form_with_csrf(request)
    mood = _int(form.get("mood"), 1, 5)
    if mood is None:
        raise HTTPException(400, "Please choose a mood.")
    allowed_emotions = set(content.EMOTIONS["pleasant"] + content.EMOTIONS["unpleasant"])
    tags = [t for t in form.getlist("tags") if t in content.TAGS]
    custom = (form.get("custom_tag") or "").strip().lower()[:24]
    if custom:
        tags.append(custom)
    note = (form.get("note") or "").strip()[:2000]
    db.run("INSERT INTO mood_entries (user_id, day, mood, stress, energy, emotions, tags, note_enc) VALUES (?,?,?,?,?,?,?,?)",
           (uid(request), insights.today(), mood, _int(form.get("stress"), 0, 10), _int(form.get("energy"), 1, 5),
            json.dumps([e for e in form.getlist("emotions") if e in allowed_emotions]), json.dumps(tags),
            encrypt(note) if note else None))
    hits = safety.screen(note) if note else []
    if hits:
        safety.log_event(uid(request), "mood_note", hits)
        return redirect("/mood?saved=1&support=1")
    nxt = form.get("next") if form.get("next") in ("/dashboard", "/mood") else "/mood"
    return redirect(f"{nxt}?saved=1")


@app.post("/mood/{entry_id}/delete")
async def mood_delete(request: Request, entry_id: int):
    await form_with_csrf(request)
    db.run("DELETE FROM mood_entries WHERE id=? AND user_id=?", (entry_id, uid(request)))
    return redirect("/mood")


# --------------------------------------------------------------------- journal
def _journal_view(r) -> dict:
    return {**dict(r), "title": decrypt(r["title_enc"]), "body": decrypt(r["body_enc"])}


@app.get("/journal", response_class=HTMLResponse)
def journal_list(request: Request, q: str = "", kind: str = ""):
    rows = db.all_("SELECT * FROM journal_entries WHERE user_id=? ORDER BY created_at DESC", (uid(request),))
    entries = [_journal_view(r) for r in rows]
    if kind in content.JOURNAL_KINDS:
        entries = [e for e in entries if e["kind"] == kind]
    if q.strip():
        # Entries are encrypted at rest, so search happens after decryption, per user.
        needle = q.strip().lower()
        entries = [e for e in entries if needle in e["title"].lower() or needle in e["body"].lower() or needle in (e["prompt"] or "").lower()]
    return render(request, "journal_list.html", entries=entries, q=q, kind=kind, total=len(rows))


@app.get("/journal/new", response_class=HTMLResponse)
def journal_new(request: Request, kind: str = "free", area: str = ""):
    kind = kind if kind in content.JOURNAL_KINDS else "free"
    focus = json.loads(request.state.user["focus_areas"]) or ["general"]
    pool = content.PROMPTS.get(area) or [p for f in focus for p in content.PROMPTS.get(f, [])] or content.PROMPTS["general"]
    return render(request, "journal_edit.html", entry=None, kind=kind, prompts=pool + content.PROMPTS["general"])


@app.post("/journal")
async def journal_create(request: Request):
    form = await form_with_csrf(request)
    kind, title, body, prompt = _journal_fields(form)
    jid = db.run("INSERT INTO journal_entries (user_id, kind, title_enc, body_enc, prompt) VALUES (?,?,?,?,?)",
                 (uid(request), kind, encrypt(title), encrypt(body), prompt))
    return _after_journal_save(request, jid, body)


def _journal_fields(form):
    kind = form.get("kind") if form.get("kind") in content.JOURNAL_KINDS else "free"
    title = (form.get("title") or "").strip()[:140]
    prompt = (form.get("prompt") or "").strip()[:300] or None
    if kind == "thought_record":
        parts = [("Situation", "situation"), ("Thought", "thought"), ("Feelings (and how strong)", "feelings"),
                 ("Evidence for", "evidence_for"), ("Evidence against", "evidence_against"), ("A more balanced thought", "balanced")]
        body = "\n\n".join(f"## {label}\n{(form.get(k) or '').strip()}" for label, k in parts if (form.get(k) or "").strip())
    elif kind == "gratitude":
        items = [(form.get(f"g{i}") or "").strip() for i in range(1, 4)]
        body = "\n".join(f"- {g}" for g in items if g)
        extra = (form.get("body") or "").strip()
        body = body + ("\n\n" + extra if extra else "")
    else:
        body = (form.get("body") or "").strip()
    if not body:
        raise HTTPException(400, "Your entry is empty — write a little, then save.")
    return kind, title, body[:20000], prompt


def _after_journal_save(request, jid, body):
    hits = safety.screen(body)
    if hits:
        safety.log_event(uid(request), "journal", hits)
        return redirect(f"/journal/{jid}?support=1")
    return redirect(f"/journal/{jid}?saved=1")


def _own_entry(request, jid):
    r = db.one("SELECT * FROM journal_entries WHERE id=? AND user_id=?", (jid, uid(request)))
    if not r:
        raise HTTPException(404, "Entry not found")
    return r


@app.get("/journal/{jid}", response_class=HTMLResponse)
def journal_view(request: Request, jid: int):
    return render(request, "journal_view.html", e=_journal_view(_own_entry(request, jid)),
                  support=request.query_params.get("support"), saved=request.query_params.get("saved"))


@app.get("/journal/{jid}/edit", response_class=HTMLResponse)
def journal_edit(request: Request, jid: int):
    e = _journal_view(_own_entry(request, jid))
    return render(request, "journal_edit.html", entry=e, kind="free" if e["kind"] in ("thought_record", "gratitude") else e["kind"], prompts=[])


@app.post("/journal/{jid}")
async def journal_update(request: Request, jid: int):
    _own_entry(request, jid)
    form = await form_with_csrf(request)
    title = (form.get("title") or "").strip()[:140]
    body = (form.get("body") or "").strip()[:20000]
    if not body:
        raise HTTPException(400, "Your entry is empty.")
    db.run("UPDATE journal_entries SET title_enc=?, body_enc=?, updated_at=CURRENT_TIMESTAMP WHERE id=? AND user_id=?",
           (encrypt(title), encrypt(body), jid, uid(request)))
    return _after_journal_save(request, jid, body)


@app.post("/journal/{jid}/delete")
async def journal_delete(request: Request, jid: int):
    await form_with_csrf(request)
    db.run("DELETE FROM journal_entries WHERE id=? AND user_id=?", (jid, uid(request)))
    return redirect("/journal")


# ------------------------------------------------------------------- companion
def purge_old_conversations(user) -> None:
    days = user["chat_retention_days"]
    if days and days > 0:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        db.run("DELETE FROM conversations WHERE user_id=? AND updated_at < ?", (user["id"], cutoff))


def messages_today(u: int) -> int:
    start = datetime.now(timezone.utc).strftime("%Y-%m-%d 00:00:00")
    return db.one("SELECT COUNT(*) c FROM messages WHERE user_id=? AND role='user' AND created_at>=?", (u, start))["c"]


@app.get("/companion", response_class=HTMLResponse)
def companion_page(request: Request, c: int | None = None):
    user = request.state.user
    purge_old_conversations(user)
    convs = db.all_("SELECT * FROM conversations WHERE user_id=? ORDER BY updated_at DESC LIMIT 30", (user["id"],))
    current, msgs = None, []
    if c:
        current = db.one("SELECT * FROM conversations WHERE id=? AND user_id=?", (c, user["id"]))
        if current:
            msgs = [{"role": m["role"], "content": decrypt(m["content_enc"]), "flagged": m["flagged"]}
                    for m in db.all_("SELECT * FROM messages WHERE conversation_id=? ORDER BY id", (c,))]
    memories = [{"id": m["id"], "text": decrypt(m["content_enc"])} for m in db.all_("SELECT * FROM memories WHERE user_id=? ORDER BY id", (user["id"],))]
    starters = ["I'm feeling overwhelmed and don't know where to start.", "Can you help me untangle a worry?",
                "I want to reflect on how my week went.", "I keep being hard on myself."]
    return render(request, "companion.html", convs=convs, current=current, msgs=msgs, memories=memories,
                  starters=starters, used=messages_today(user["id"]), limit=plan(request)["companion_daily"],
                  configured=companion.is_configured())


def sse(obj) -> str:
    return f"data: {json.dumps(obj)}\n\n"


@app.post("/api/companion/send")
async def companion_send(request: Request):
    check_api_csrf(request)
    user = request.state.user
    body = await request.json()
    text = str(body.get("message") or "").strip()[:4000]
    if not text:
        return JSONResponse({"error": "Message is empty"}, status_code=400)

    hits = safety.screen(text)
    over_limit = messages_today(user["id"]) >= plan(request)["companion_daily"]

    conv_id = body.get("conversation_id")
    conv = db.one("SELECT * FROM conversations WHERE id=? AND user_id=?", (conv_id, user["id"])) if conv_id else None
    if conv is None:
        conv_id = db.run("INSERT INTO conversations (user_id, title_enc) VALUES (?,?)", (user["id"], encrypt(text[:60])))
    else:
        conv_id = conv["id"]

    async def gen():
        yield sse({"type": "meta", "conversation_id": conv_id})
        if hits:
            safety.log_event(user["id"], "companion", hits)
            yield sse({"type": "crisis", **safety.crisis_payload(hits, user["region"])})
        if over_limit and not hits:
            yield sse({"type": "error", "message": f"You've reached today's {plan(request)['companion_daily']} messages on the {plan(request)['name']} plan. "
                                                    "Your journal and toolkit are always available."})
            return
        db.run("INSERT INTO messages (conversation_id, user_id, role, content_enc, flagged) VALUES (?,?,?,?,?)",
               (conv_id, user["id"], "user", encrypt(text), ",".join(hits) or None))
        db.run("UPDATE conversations SET updated_at=CURRENT_TIMESTAMP WHERE id=?", (conv_id,))
        if not companion.is_configured():
            yield sse({"type": "error", "message": "The AI companion isn't connected yet: the server has no ANTHROPIC_API_KEY configured. "
                                                    "Your message was saved. (See README → Configuration.)"})
            return
        reply = []
        try:
            async for chunk in companion.stream_reply(user, conv_id):
                reply.append(chunk)
                yield sse({"type": "text", "text": chunk})
        except companion.CompanionError as e:
            yield sse({"type": "error", "message": str(e)})
        finally:
            if reply:
                db.run("INSERT INTO messages (conversation_id, user_id, role, content_enc) VALUES (?,?,?,?)",
                       (conv_id, user["id"], "assistant", encrypt("".join(reply))))
        yield sse({"type": "done"})

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


@app.post("/companion/{cid}/delete")
async def conversation_delete(request: Request, cid: int):
    await form_with_csrf(request)
    db.run("DELETE FROM conversations WHERE id=? AND user_id=?", (cid, uid(request)))
    return redirect("/companion")


@app.post("/memories")
async def memory_add(request: Request):
    form = await form_with_csrf(request)
    text = (form.get("text") or "").strip()[:280]
    if text and db.one("SELECT COUNT(*) c FROM memories WHERE user_id=?", (uid(request),))["c"] < 30:
        db.run("INSERT INTO memories (user_id, content_enc) VALUES (?,?)", (uid(request), encrypt(text)))
    back = form.get("back") if form.get("back", "").startswith("/") else "/companion"
    return redirect(back)


@app.post("/memories/{mid}/delete")
async def memory_delete(request: Request, mid: int):
    form = await form_with_csrf(request)
    db.run("DELETE FROM memories WHERE id=? AND user_id=?", (mid, uid(request)))
    back = form.get("back") if form.get("back", "").startswith("/") else "/companion"
    return redirect(back)


# --------------------------------------------------------------------- toolkit
@app.get("/toolkit", response_class=HTMLResponse)
def toolkit(request: Request):
    counts = {r["tool_slug"]: r["c"] for r in db.all_("SELECT tool_slug, COUNT(*) c FROM tool_sessions WHERE user_id=? GROUP BY tool_slug", (uid(request),))}
    focus = json.loads(request.state.user["focus_areas"])
    helps = insights.what_helps(uid(request))
    proven = {t["slug"] for t in helps["works"]}
    for_you = [t for t in content.TOOLS if set(t["helps"]) & set(focus) and t["slug"] not in proven][:3]
    return render(request, "toolkit.html", tools=content.TOOLS, counts=counts, for_you=for_you, helps=helps,
                  effects={t["slug"]: t for t in helps["tools"]})


@app.get("/toolkit/{slug}", response_class=HTMLResponse)
def tool_page(request: Request, slug: str):
    tool = content.TOOLS_BY_SLUG.get(slug)
    if not tool:
        raise HTTPException(404, "Tool not found")
    return render(request, "tool.html", tool=tool, effect=insights.tool_effect(uid(request), slug))


@app.post("/api/tools/{slug}/complete")
async def tool_complete(request: Request, slug: str):
    check_api_csrf(request)
    if slug not in content.TOOLS_BY_SLUG:
        return JSONResponse({"error": "Unknown tool"}, status_code=404)
    body = await request.json()
    helpful = body.get("helpful")
    helpful = None if helpful is None else (1 if helpful else 0)
    if body.get("session_id"):
        db.run("UPDATE tool_sessions SET helpful=? WHERE id=? AND user_id=?", (helpful, int(body["session_id"]), uid(request)))
        return {"ok": True, "session_id": body["session_id"]}
    before, after = _int(body.get("stress_before"), 0, 10), _int(body.get("stress_after"), 0, 10)
    sid = db.run("INSERT INTO tool_sessions (user_id, tool_slug, helpful, stress_before, stress_after) VALUES (?,?,?,?,?)",
                 (uid(request), slug, helpful, before, after))
    return {"ok": True, "session_id": sid, "effect": insights.tool_effect(uid(request), slug)}


# ----------------------------------------------------------- goals/programmes
@app.get("/goals", response_class=HTMLResponse)
def goals_page(request: Request):
    u = uid(request)
    enrol = {e["programme_slug"]: json.loads(e["completed_days"]) for e in db.all_("SELECT * FROM programme_enrolments WHERE user_id=?", (u,))}
    return render(request, "goals.html", goals=insights.goal_progress(u), programmes=content.PROGRAMMES, enrol=enrol,
                  plan=plan(request), error=request.query_params.get("error"))


@app.post("/goals")
async def goal_add(request: Request):
    form = await form_with_csrf(request)
    title = (form.get("title") or "").strip()[:120]
    if not title:
        return redirect("/goals")
    active = db.one("SELECT COUNT(*) c FROM goals WHERE user_id=? AND archived=0", (uid(request),))["c"]
    if active >= plan(request)["goals_max"]:
        return redirect("/goals?error=limit")
    target = _int(form.get("weekly_target"), 1, 7) or 3
    area = form.get("area") if form.get("area") in content.FOCUS_AREAS else None
    db.run("INSERT INTO goals (user_id, title, area, weekly_target) VALUES (?,?,?,?)", (uid(request), title, area, target))
    return redirect("/goals")


def _own_goal(request, gid):
    g = db.one("SELECT * FROM goals WHERE id=? AND user_id=?", (gid, uid(request)))
    if not g:
        raise HTTPException(404, "Goal not found")
    return g


@app.post("/goals/{gid}/toggle")
async def goal_toggle(request: Request, gid: int):
    form = await form_with_csrf(request)
    _own_goal(request, gid)
    t = insights.today()
    if db.one("SELECT 1 FROM goal_checkins WHERE goal_id=? AND day=?", (gid, t)):
        db.run("DELETE FROM goal_checkins WHERE goal_id=? AND day=?", (gid, t))
    else:
        db.run("INSERT INTO goal_checkins (goal_id, user_id, day) VALUES (?,?,?)", (gid, uid(request), t))
    return redirect(form.get("back") if form.get("back") in ("/dashboard", "/goals") else "/goals")


@app.post("/goals/{gid}/archive")
async def goal_archive(request: Request, gid: int):
    await form_with_csrf(request)
    _own_goal(request, gid)
    db.run("UPDATE goals SET archived=1 WHERE id=?", (gid,))
    return redirect("/goals")


@app.get("/programmes/{slug}", response_class=HTMLResponse)
def programme_page(request: Request, slug: str):
    p = content.PROGRAMMES_BY_SLUG.get(slug)
    if not p:
        raise HTTPException(404, "Programme not found")
    e = db.one("SELECT * FROM programme_enrolments WHERE user_id=? AND programme_slug=?", (uid(request), slug))
    return render(request, "programme.html", p=p, enrolled=e is not None, done=json.loads(e["completed_days"]) if e else [],
                  allowed=p["tier"] in plan(request)["programmes"])


@app.post("/programmes/{slug}/enrol")
async def programme_enrol(request: Request, slug: str):
    await form_with_csrf(request)
    p = content.PROGRAMMES_BY_SLUG.get(slug)
    if not p:
        raise HTTPException(404)
    if p["tier"] not in plan(request)["programmes"]:
        return redirect("/plans?from=programme")
    db.run("INSERT OR IGNORE INTO programme_enrolments (user_id, programme_slug) VALUES (?,?)", (uid(request), slug))
    return redirect(f"/programmes/{slug}")


@app.post("/programmes/{slug}/day/{n}")
async def programme_day(request: Request, slug: str, n: int):
    await form_with_csrf(request)
    e = db.one("SELECT * FROM programme_enrolments WHERE user_id=? AND programme_slug=?", (uid(request), slug))
    p = content.PROGRAMMES_BY_SLUG.get(slug)
    if not e or not p or not (0 <= n < len(p["days"])):
        raise HTTPException(404)
    done = set(json.loads(e["completed_days"]))
    done.symmetric_difference_update({n})
    db.run("UPDATE programme_enrolments SET completed_days=? WHERE id=?", (json.dumps(sorted(done)), e["id"]))
    return redirect(f"/programmes/{slug}#day-{n}")


# ----------------------------------------------------------------- personality
def _latest_personality(u: int):
    r = db.one("SELECT * FROM personality_results WHERE user_id=? ORDER BY id DESC LIMIT 1", (u,))
    if not r:
        return None
    scores = json.loads(r["scores"])
    return {"id": r["id"], "scores": scores, "shared": bool(r["share_with_companion"]), "created_at": r["created_at"],
            "traits": personality.describe(scores), "headline": personality.headline(scores)}


@app.get("/personality", response_class=HTMLResponse)
def personality_page(request: Request):
    u = uid(request)
    latest = _latest_personality(u)
    history = []
    for r in db.all_("SELECT * FROM personality_results WHERE user_id=? ORDER BY id DESC", (u,))[1:]:
        sc = json.loads(r["scores"])
        history.append({"id": r["id"], "created_at": r["created_at"], "scores": sc, "headline": personality.headline(sc)})
    return render(request, "personality.html", latest=latest, history=history, new=request.query_params.get("new"))


@app.get("/personality/test", response_class=HTMLResponse)
def personality_test(request: Request):
    return render(request, "personality_test.html", questions=list(enumerate(personality.ITEMS)), scale=personality.SCALE,
                  missing=request.query_params.get("missing"))


@app.post("/personality")
async def personality_submit(request: Request):
    form = await form_with_csrf(request)
    answers = {}
    for i in range(len(personality.ITEMS)):
        v = _int(form.get(f"q{i}"), 1, 5)
        if v is None:
            return redirect(f"/personality/test?missing={i + 1}")
        answers[i] = v
    scores = personality.score(answers)  # raw answers are discarded; only trait scores are stored
    previous = _latest_personality(uid(request))
    db.run("INSERT INTO personality_results (user_id, scores, share_with_companion) VALUES (?,?,?)",
           (uid(request), json.dumps(scores), 1 if previous and previous["shared"] else 0))
    return redirect("/personality?new=1")


@app.post("/personality/share")
async def personality_share(request: Request):
    form = await form_with_csrf(request)
    latest = _latest_personality(uid(request))
    if latest:
        db.run("UPDATE personality_results SET share_with_companion=? WHERE id=? AND user_id=?",
               (1 if form.get("share") == "1" else 0, latest["id"], uid(request)))
    return redirect("/personality")


@app.post("/personality/{rid}/delete")
async def personality_delete(request: Request, rid: int):
    await form_with_csrf(request)
    db.run("DELETE FROM personality_results WHERE id=? AND user_id=?", (rid, uid(request)))
    return redirect("/personality")


# -------------------------------------------------------------------- progress
@app.get("/progress", response_class=HTMLResponse)
def progress_page(request: Request, range: int = 30):
    u = uid(request)
    pl = plan(request)
    days = min(pl["insight_days"], range if range in (7, 30, 90) else 30)
    tools = db.all_("SELECT tool_slug, COUNT(*) c, SUM(CASE WHEN helpful=1 THEN 1 ELSE 0 END) h FROM tool_sessions WHERE user_id=? GROUP BY tool_slug ORDER BY c DESC", (u,))
    counts = {
        "journal": db.one("SELECT COUNT(*) c FROM journal_entries WHERE user_id=?", (u,))["c"],
        "tools": sum(t["c"] for t in tools),
        "checkins": db.one("SELECT COUNT(*) c FROM mood_entries WHERE user_id=?", (u,))["c"],
        "goal_days": db.one("SELECT COUNT(*) c FROM goal_checkins WHERE user_id=?", (u,))["c"],
    }
    enrol = db.all_("SELECT * FROM programme_enrolments WHERE user_id=?", (u,))
    milestones = []
    for n, label in [(1, "First check-in"), (7, "7 check-ins"), (30, "30 check-ins")]:
        if counts["checkins"] >= n:
            milestones.append(label)
    if counts["journal"] >= 1:
        milestones.append("First journal entry")
    if counts["tools"] >= 5:
        milestones.append("5 toolkit sessions")
    return render(request, "progress.html", week=insights.summary(u, 7), month=insights.summary(u, min(days, 30)),
                  series=insights.daily_series(u, days), days=days, tools=tools, counts=counts,
                  goals=insights.goal_progress(u), consistency=insights.consistency(u),
                  enrolments=[(content.PROGRAMMES_BY_SLUG[e["programme_slug"]], json.loads(e["completed_days"])) for e in enrol if e["programme_slug"] in content.PROGRAMMES_BY_SLUG],
                  milestones=milestones, plan=pl, range=range, helps=insights.what_helps(u))


# -------------------------------------------------------------------- settings
@app.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request):
    memories = [{"id": m["id"], "text": decrypt(m["content_enc"])} for m in db.all_("SELECT * FROM memories WHERE user_id=? ORDER BY id", (uid(request),))]
    return render(request, "settings.html", memories=memories, saved=request.query_params.get("saved"), error=request.query_params.get("error"))


@app.post("/settings")
async def settings_save(request: Request):
    form = await form_with_csrf(request)
    name = (form.get("name") or "").strip()[:40] or request.state.user["display_name"]
    style = form.get("comm_style") if form.get("comm_style") in content.COMM_STYLES else "warm"
    region = form.get("region") if form.get("region") in safety.REGIONS else "GB"
    retention = _int(form.get("chat_retention_days"), 0, 365)
    retention = retention if retention in (0, 7, 30, 90) else 90
    goals = [g.strip()[:120] for g in (form.get("goals") or "").split("\n") if g.strip()][:5]
    db.run("UPDATE users SET display_name=?, comm_style=?, region=?, chat_retention_days=?, focus_areas=?, activities=?, goals_text=? WHERE id=?",
           (name, style, region, retention, json.dumps(_pick(form, "focus", content.FOCUS_AREAS)),
            json.dumps(_pick(form, "activities", content.ACTIVITIES)), json.dumps(goals), uid(request)))
    return redirect("/settings?saved=1")


@app.get("/settings/export")
def export_data(request: Request):
    u = uid(request)
    user = dict(request.state.user)
    for k in ("password_hash", "csrf"):
        user.pop(k, None)
    data = {
        "exported_at": security.now_iso(),
        "account": user,
        "mood_entries": [{**dict(r), "note": decrypt(r["note_enc"]), "note_enc": None} for r in db.all_("SELECT * FROM mood_entries WHERE user_id=?", (u,))],
        "journal_entries": [{k: v for k, v in _journal_view(r).items() if not k.endswith("_enc")} for r in db.all_("SELECT * FROM journal_entries WHERE user_id=?", (u,))],
        "conversations": [{"id": c["id"], "title": decrypt(c["title_enc"]), "created_at": c["created_at"],
                           "messages": [{"role": m["role"], "content": decrypt(m["content_enc"]), "created_at": m["created_at"]}
                                        for m in db.all_("SELECT * FROM messages WHERE conversation_id=? ORDER BY id", (c["id"],))]}
                          for c in db.all_("SELECT * FROM conversations WHERE user_id=?", (u,))],
        "memories": [decrypt(m["content_enc"]) for m in db.all_("SELECT * FROM memories WHERE user_id=?", (u,))],
        "goals": [dict(g) for g in db.all_("SELECT * FROM goals WHERE user_id=?", (u,))],
        "goal_checkins": [dict(g) for g in db.all_("SELECT goal_id, day FROM goal_checkins WHERE user_id=?", (u,))],
        "tool_sessions": [dict(t) for t in db.all_("SELECT tool_slug, helpful, stress_before, stress_after, created_at FROM tool_sessions WHERE user_id=?", (u,))],
        "programmes": [dict(p) for p in db.all_("SELECT programme_slug, completed_days, started_at FROM programme_enrolments WHERE user_id=?", (u,))],
        "personality_results": [{"scores": json.loads(r["scores"]), "shared_with_companion": bool(r["share_with_companion"]), "created_at": r["created_at"]}
                                for r in db.all_("SELECT * FROM personality_results WHERE user_id=? ORDER BY id", (u,))],
    }
    return Response(json.dumps(data, indent=2, default=str), media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="tend-export-{insights.today()}.json"'})


@app.post("/settings/delete-chats")
async def delete_chats(request: Request):
    await form_with_csrf(request)
    db.run("DELETE FROM conversations WHERE user_id=?", (uid(request),))
    return redirect("/settings?saved=chats")


@app.post("/settings/delete-account")
async def delete_account(request: Request):
    form = await form_with_csrf(request)
    if not security.verify_password(form.get("password") or "", request.state.user["password_hash"]):
        return redirect("/settings?error=password#danger")
    db.run("DELETE FROM users WHERE id=?", (uid(request),))  # cascades to every table
    resp = redirect("/?deleted=1")
    resp.delete_cookie(security.SESSION_COOKIE, path="/")
    return resp


@app.get("/plans", response_class=HTMLResponse)
def plans_page(request: Request):
    return render(request, "plans.html", plans=content.PLANS)


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: HTTPException):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"error": exc.detail}, status_code=exc.status_code)
    return render(request, "error.html", status_code=exc.status_code, code=exc.status_code, detail=exc.detail)
