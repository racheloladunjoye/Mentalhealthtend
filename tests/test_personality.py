"""Personality questionnaire: scoring, storage, privacy and sharing."""
import json

import pytest
from fastapi.testclient import TestClient

from tests.test_app import new_client, onboard, register  # also sets test env vars
from app import companion, db, personality, security
from app.main import app


@pytest.fixture(scope="module", autouse=True)
def _db():
    security._hits.clear()  # other modules use up the sign-up rate limit
    with TestClient(app):
        yield


def answers_for(trait_high: str) -> dict:
    """Agree strongly with one trait's positive items, neutral elsewhere."""
    out = {}
    for i, (t, key, _) in enumerate(personality.ITEMS):
        out[f"q{i}"] = str((5 if key == 1 else 1) if t == trait_high else 3)
    return out


def test_item_bank_is_balanced():
    counts = {t: sum(1 for x, _, _ in personality.ITEMS if x == t) for t in personality.TRAITS}
    assert counts == {"O": 10, "C": 10, "E": 10, "A": 10, "N": 10}


def test_scoring_and_reverse_keys():
    assert personality.score({i: 3 for i in range(50)}) == {t: 50 for t in personality.TRAITS}
    hi = {i: (5 if key == 1 else 1) for i, (t, key, _) in enumerate(personality.ITEMS)}
    lo = {i: (1 if key == 1 else 5) for i, (t, key, _) in enumerate(personality.ITEMS)}
    assert set(personality.score(hi).values()) == {100}
    assert set(personality.score(lo).values()) == {0}
    assert personality.band(39) == "low" and personality.band(50) == "mid" and personality.band(61) == "high"


def test_full_flow_privacy_and_sharing():
    c = new_client()
    register(c, "persona@test.test")
    token = onboard(c)
    assert "Start — about 5 minutes" in c.get("/personality").text
    assert c.get("/personality/test").text.count('class="likert card"') == 50

    # incomplete submission is rejected
    partial = {"csrf": token, **answers_for("E")}
    partial.pop("q7")
    r = c.post("/personality", data=partial, follow_redirects=False)
    assert r.headers["location"] == "/personality/test?missing=8"

    r = c.post("/personality", data={"csrf": token, **answers_for("E")}, follow_redirects=False)
    assert r.headers["location"] == "/personality?new=1"
    page = c.get("/personality").text
    assert "Outgoing and energetic" in page and "Currently private" in page
    assert "Your personality" in c.get("/dashboard").text

    row = db.one("SELECT * FROM personality_results ORDER BY id DESC")
    assert json.loads(row["scores"])["E"] == 100
    assert set(dict(row).keys()) == {"id", "user_id", "scores", "share_with_companion", "created_at"}  # no raw answers

    # companion sees traits only after the user opts in
    user = db.one("SELECT * FROM users WHERE email='persona@test.test'")
    assert "Big Five" not in companion.build_system(user)
    c.post("/personality/share", data={"csrf": token, "share": "1"})
    assert "Extraversion 100/100" in companion.build_system(user)
    c.post("/personality/share", data={"csrf": token, "share": "0"})
    assert "Big Five" not in companion.build_system(user)

    # retake keeps history; export includes results; delete works
    c.post("/personality", data={"csrf": token, **answers_for("C")})
    assert "Earlier results" in c.get("/personality").text
    assert len(c.get("/settings/export").json()["personality_results"]) == 2
    rid = db.one("SELECT id FROM personality_results WHERE user_id=? ORDER BY id DESC", (user["id"],))["id"]
    c.post(f"/personality/{rid}/delete", data={"csrf": token})
    assert db.one("SELECT COUNT(*) n FROM personality_results WHERE user_id=?", (user["id"],))["n"] == 1


def test_cannot_touch_someone_elses_results():
    a, b = new_client(), new_client()
    register(a, "pa@test.test")
    ta = onboard(a)
    register(b, "pb@test.test")
    tb = onboard(b)
    a.post("/personality", data={"csrf": ta, **answers_for("O")})
    rid = db.one("SELECT id FROM personality_results ORDER BY id DESC")["id"]
    b.post(f"/personality/{rid}/delete", data={"csrf": tb})
    assert db.one("SELECT COUNT(*) n FROM personality_results WHERE id=?", (rid,))["n"] == 1
    assert "Start — about 5 minutes" in b.get("/personality").text
