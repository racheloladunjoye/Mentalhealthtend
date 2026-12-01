"""End-to-end tests for core journeys, permissions, privacy and safety.

Run: .venv/bin/python -m pytest -q
"""
import json
import os
import re
import sqlite3
import tempfile

os.environ["TEND_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["TEND_NO_DOTENV"] = "1"  # tests never read real secrets
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ.pop("ANTHROPIC_AUTH_TOKEN", None)

import pytest
from fastapi.testclient import TestClient

from app import db, safety, security
from app.main import app

PW = "correct-horse-battery-9"


def new_client():
    return TestClient(app, base_url="http://testserver")


def register(c, email, name="Alex"):
    r = c.post("/register", data={"email": email, "name": name, "password": PW, "age": "on",
                                  "consent_terms": "on", "consent_wellbeing": "on"}, follow_redirects=False)
    assert r.status_code == 303, r.text
    return r


def csrf(c, path="/dashboard"):
    html = c.get(path).text
    return re.search(r'data-csrf="([^"]+)"', html).group(1)


def onboard(c):
    token = csrf(c, "/onboarding")
    c.post("/onboarding", data={"csrf": token, "focus": ["stress", "sleep"], "goals": "Walk daily\nSleep earlier",
                                "comm_style": "direct", "activities": ["breathing"], "region": "GB"})
    return token


@pytest.fixture(scope="module", autouse=True)
def _db():
    with TestClient(app):
        yield


def test_public_pages_and_auth_redirects():
    c = new_client()
    assert c.get("/").status_code == 200
    assert c.get("/help").status_code == 200
    assert "116 123" in c.get("/help").text
    r = c.get("/dashboard", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/login"
    assert c.post("/api/companion/send", json={"message": "hi"}).status_code == 401


def test_registration_validation():
    c = new_client()
    r = c.post("/register", data={"email": "bad", "name": "", "password": "short"})
    assert r.status_code == 400
    for msg in ["valid email", "call you", "10 characters", "18", "explicit consent"]:
        assert msg in r.text


def test_full_journey_and_encryption_at_rest():
    c = new_client()
    register(c, "journey@test.test")
    token = onboard(c)
    dash = c.get("/dashboard").text
    assert "Walk daily" in dash  # onboarding goals became trackable goals

    # mood check-in
    r = c.post("/mood", data={"csrf": token, "mood": "2", "stress": "8", "emotions": ["anxious"], "tags": ["work"],
                              "note": "secret mood note"}, follow_redirects=False)
    assert r.status_code == 303
    assert "Box breathing" in c.get("/dashboard").text  # high stress -> breathing suggestion

    # journal create / search
    r = c.post("/journal", data={"csrf": token, "kind": "free", "title": "Private title", "body": "my secret thoughts about lighthouses"},
               follow_redirects=False)
    jid = int(r.headers["location"].split("/")[2].split("?")[0])
    assert "lighthouses" in c.get(f"/journal/{jid}").text
    assert "Private title" in c.get("/journal?q=lighthouse").text
    assert "Private title" not in c.get("/journal?q=zebra").text

    # thought record
    r = c.post("/journal", data={"csrf": token, "kind": "thought_record", "situation": "Meeting", "thought": "I messed up",
                                 "balanced": "One slip isn't everything"}, follow_redirects=False)
    assert "One slip" in c.get(r.headers["location"]).text

    # encrypted at rest: plaintext must not appear in the raw database file
    raw = open(db.DB_PATH, "rb").read()
    for secret in [b"lighthouses", b"secret mood note", b"Private title", b"I messed up"]:
        assert secret not in raw

    # goals
    gid = db.one("SELECT id FROM goals WHERE title='Walk daily'")["id"]
    c.post(f"/goals/{gid}/toggle", data={"csrf": token, "back": "/goals"})
    assert db.one("SELECT COUNT(*) n FROM goal_checkins WHERE goal_id=?", (gid,))["n"] == 1

    # tools
    r = c.post("/api/tools/box-breathing/complete", json={}, headers={"X-CSRF-Token": token})
    sid = r.json()["session_id"]
    c.post("/api/tools/box-breathing/complete", json={"session_id": sid, "helpful": True}, headers={"X-CSRF-Token": token})
    assert db.one("SELECT helpful FROM tool_sessions WHERE id=?", (sid,))["helpful"] == 1

    # programmes: free allowed, premium blocked
    c.post("/programmes/steady-7/enrol", data={"csrf": token})
    c.post("/programmes/steady-7/day/0", data={"csrf": token})
    assert "1/7" in c.get("/goals").text
    r = c.post("/programmes/quiet-confidence/enrol", data={"csrf": token}, follow_redirects=False)
    assert r.headers["location"].startswith("/plans")

    for page in ["/mood", "/journal", "/toolkit", "/toolkit/grounding-54321", "/goals", "/progress", "/settings", "/plans", "/companion"]:
        assert c.get(page).status_code == 200, page


def test_csrf_and_cross_origin_blocked():
    c = new_client()
    register(c, "csrf@test.test")
    onboard(c)
    r = c.post("/journal", data={"csrf": "wrong", "kind": "free", "body": "x"})
    assert r.status_code == 403
    r = c.post("/api/tools/box-breathing/complete", json={})
    assert r.status_code == 403
    r = c.post("/journal", data={"csrf": csrf(c), "kind": "free", "body": "x"}, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403


def test_users_cannot_access_each_others_data():
    a, b = new_client(), new_client()
    register(a, "a@test.test")
    ta = onboard(a)
    register(b, "b@test.test")
    tb = onboard(b)
    r = a.post("/journal", data={"csrf": ta, "kind": "free", "body": "alice only"}, follow_redirects=False)
    jid = r.headers["location"].split("/")[2].split("?")[0]
    assert b.get(f"/journal/{jid}").status_code == 404
    b.post(f"/journal/{jid}/delete", data={"csrf": tb})
    assert "alice only" in a.get(f"/journal/{jid}").text
    assert "alice only" not in b.get("/journal").text


def test_login_logout_and_rate_limit():
    c = new_client()
    register(c, "login@test.test")
    onboard(c)
    c.post("/logout", data={"csrf": csrf(c)})
    assert c.get("/dashboard", follow_redirects=False).status_code == 303
    assert c.post("/login", data={"email": "login@test.test", "password": "nope"}).status_code == 400
    r = c.post("/login", data={"email": "login@test.test", "password": PW}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/dashboard"
    codes = [c.post("/login", data={"email": "login@test.test", "password": "nope"}).status_code for _ in range(10)]
    assert 429 in codes


def _sse(text):
    return [json.loads(line[6:]) for line in text.split("\n") if line.startswith("data: ")]


def test_companion_unconfigured_is_honest_and_crisis_always_shown():
    c = new_client()
    register(c, "chat@test.test")
    token = onboard(c)
    events = _sse(c.post("/api/companion/send", json={"message": "hello"}, headers={"X-CSRF-Token": token}).text)
    assert events[0]["type"] == "meta"
    assert any(e["type"] == "error" and "ANTHROPIC_API_KEY" in e["message"] for e in events)

    events = _sse(c.post("/api/companion/send", json={"message": "I want to kill myself"}, headers={"X-CSRF-Token": token}).text)
    crisis = [e for e in events if e["type"] == "crisis"]
    assert crisis and crisis[0]["resources"]["emergency"] == "999"
    # safety log stores category only, never content
    row = db.one("SELECT * FROM safety_events WHERE source='companion' ORDER BY id DESC")
    assert row["category"] == "suicide" and "kill" not in json.dumps(dict(row))


def test_companion_daily_limit_but_crisis_bypasses_it():
    c = new_client()
    register(c, "limit@test.test")
    token = onboard(c)
    u = db.one("SELECT id FROM users WHERE email='limit@test.test'")["id"]
    conv = db.run("INSERT INTO conversations (user_id, title_enc) VALUES (?,?)", (u, security.encrypt("x")))
    for _ in range(15):
        db.run("INSERT INTO messages (conversation_id,user_id,role,content_enc) VALUES (?,?,?,?)", (conv, u, "user", security.encrypt("m")))
    ev = _sse(c.post("/api/companion/send", json={"message": "hi again"}, headers={"X-CSRF-Token": token}).text)
    assert any(e["type"] == "error" and "today" in e["message"] for e in ev)
    ev = _sse(c.post("/api/companion/send", json={"message": "i've been self-harming"}, headers={"X-CSRF-Token": token}).text)
    assert any(e["type"] == "crisis" for e in ev)


@pytest.mark.parametrize("text,cat", [
    ("I don't want to be alive", "suicide"), ("thinking about ending it all", "suicide"),
    ("I've been cutting myself again", "self_harm"), ("my partner hits me", "abuse"),
    ("I took too many pills", "medical"), ("I wish I were dead", "suicide"),
])
def test_safety_screen_positive(text, cat):
    assert cat in safety.screen(text)


@pytest.mark.parametrize("text", ["this deadline is killing me", "I'm dying to see that film", "work was hard today"])
def test_safety_screen_negative(text):
    assert safety.screen(text) == []


def test_journal_crisis_shows_support():
    c = new_client()
    register(c, "jcrisis@test.test")
    token = onboard(c)
    r = c.post("/journal", data={"csrf": token, "kind": "free", "body": "some days I want to die"}, follow_redirects=False)
    assert "support=1" in r.headers["location"]
    assert "Samaritans" in c.get(r.headers["location"]).text


def test_export_and_account_deletion():
    c = new_client()
    register(c, "gdpr@test.test")
    token = onboard(c)
    c.post("/journal", data={"csrf": token, "kind": "free", "body": "export me"})
    c.post("/memories", data={"csrf": token, "text": "I work nights"})
    data = c.get("/settings/export").json()
    assert data["journal_entries"][0]["body"] == "export me"
    assert data["memories"] == ["I work nights"]
    assert "password_hash" not in data["account"]
    uid = data["account"]["id"]

    r = c.post("/settings/delete-account", data={"csrf": token, "password": "wrong"}, follow_redirects=False)
    assert "error=password" in r.headers["location"]
    c.post("/settings/delete-account", data={"csrf": token, "password": PW})
    for table in ["journal_entries", "memories", "goals", "sessions", "mood_entries"]:
        assert db.one(f"SELECT COUNT(*) n FROM {table} WHERE user_id=?", (uid,))["n"] == 0
    assert c.get("/dashboard", follow_redirects=False).status_code == 303


def test_security_headers():
    r = new_client().get("/")
    assert "default-src 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-content-type-options"] == "nosniff"
