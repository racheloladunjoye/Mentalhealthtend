"""'What helps me': before/after stress ratings on toolkit exercises."""
import sqlite3

import pytest
from fastapi.testclient import TestClient

from tests.test_app import new_client, onboard, register  # also sets test env vars
from app import companion, db, insights, security
from app.main import app


@pytest.fixture(scope="module", autouse=True)
def _db():
    security._hits.clear()
    with TestClient(app):
        yield


def complete(c, token, slug, before, after, **extra):
    return c.post(f"/api/tools/{slug}/complete", json={"stress_before": before, "stress_after": after, **extra},
                  headers={"X-CSRF-Token": token}).json()


def test_ratings_stored_and_validated():
    c = new_client()
    register(c, "helps1@test.test")
    token = onboard(c)
    r = complete(c, token, "box-breathing", 8, 4)
    row = db.one("SELECT * FROM tool_sessions WHERE id=?", (r["session_id"],))
    assert (row["stress_before"], row["stress_after"]) == (8, 4)
    assert r["effect"]["n"] == 1 and "from 8 to 4" in r["effect"]["text"]
    # out-of-range and skipped ratings are stored as empty, not rejected
    r = complete(c, token, "box-breathing", 42, None)
    row = db.one("SELECT * FROM tool_sessions WHERE id=?", (r["session_id"],))
    assert row["stress_before"] is None and row["stress_after"] is None
    # helpful feedback still works on the same session
    c.post("/api/tools/box-breathing/complete", json={"session_id": r["session_id"], "helpful": True}, headers={"X-CSRF-Token": token})
    assert db.one("SELECT helpful FROM tool_sessions WHERE id=?", (r["session_id"],))["helpful"] == 1


def test_what_helps_ranking_and_surfaces():
    c = new_client()
    register(c, "helps2@test.test")
    token = onboard(c)
    uid = db.one("SELECT id FROM users WHERE email='helps2@test.test'")["id"]

    assert "Rate your stress before and after" in c.get("/progress").text  # empty state

    complete(c, token, "box-breathing", 8, 5)
    complete(c, token, "box-breathing", 7, 4)       # avg drop 3 over 2 -> works
    complete(c, token, "body-scan", 6, 6)
    complete(c, token, "body-scan", 5, 5)           # no change -> not "works"
    complete(c, token, "grounding-54321", 6, 3)     # single session -> not yet "works"

    h = insights.what_helps(uid)
    assert [t["slug"] for t in h["works"]] == ["box-breathing"]
    assert h["tools"][0]["slug"] == "box-breathing" and h["tools"][0]["avg_drop"] == 3.0
    assert h["overall"]["n"] == 5 and h["overall"]["improved"] == 3

    progress = c.get("/progress").text
    assert "What helps you" in progress and "Works for you" in progress
    assert "dropped by 3 points on average across 2 sessions" in progress
    assert "What's worked for you" in c.get("/toolkit").text
    assert "Works for you" in c.get("/toolkit/box-breathing").text

    # on a hard day, the proven tool is suggested first with its evidence
    c.post("/mood", data={"csrf": token, "mood": "2", "stress": "8"})
    user = db.one("SELECT * FROM users WHERE id=?", (uid,))
    recs = insights.recommendations(user)
    assert recs[0]["href"] == "/toolkit/box-breathing" and "helped you before" in recs[0]["why"]

    # the companion knows what works (it's the user's own data)
    assert "Box breathing (down 3 points" in companion.build_system(user)

    # export includes ratings
    exported = c.get("/settings/export").json()["tool_sessions"]
    assert {"stress_before", "stress_after"} <= set(exported[0])


def test_old_database_is_migrated(tmp_path, monkeypatch):
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE tool_sessions (id INTEGER PRIMARY KEY, user_id INTEGER, tool_slug TEXT, helpful INTEGER, created_at TEXT)")
    con.commit()
    con.close()
    monkeypatch.setattr(db, "DB_PATH", path)
    db.init_db()
    cols = {r[1] for r in sqlite3.connect(path).execute("PRAGMA table_info(tool_sessions)")}
    assert {"stress_before", "stress_after"} <= cols
