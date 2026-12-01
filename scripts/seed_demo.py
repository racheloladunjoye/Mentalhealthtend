"""Development only: create a clearly-labelled demo account with 4 weeks of history,
so charts and insights can be reviewed. Never run against production.

    .venv/bin/python -m scripts.seed_demo
Login: demo@tend.test / demo-account-only-123
"""
import json
import os
import random
from datetime import date, timedelta

from app import db, security

EMAIL, PASSWORD = "demo@tend.test", "demo-account-only-123"


def ensure_demo():
    """Create the demo account only if it doesn't exist (used by hosted demo mode)."""
    db.init_db()
    if not db.one("SELECT 1 FROM users WHERE email=?", (EMAIL,)):
        main()


def main():
    if security.ENV == "production" and not os.environ.get("TEND_DEMO_MODE"):
        raise SystemExit("Refusing to seed demo data in production.")
    db.init_db()
    db.run("DELETE FROM users WHERE email=?", (EMAIL,))
    now = security.now_iso()
    uid = db.run(
        "INSERT INTO users (email,password_hash,display_name,plan,onboarded,focus_areas,goals_text,activities,consent_wellbeing_at,consent_terms_at) "
        "VALUES (?,?,?,?,?,?,?,?,?,?)",
        (EMAIL, security.hash_password(PASSWORD), "Demo", "premium", 1, json.dumps(["stress", "sleep", "confidence"]),
         json.dumps(["Walk at lunch", "Phone away by 11pm"]), json.dumps(["breathing", "journaling"]), now, now))
    rnd = random.Random(7)
    for i in range(27, 0, -1):
        if rnd.random() < 0.2:
            continue
        day = (date.today() - timedelta(days=i)).isoformat()
        tags = rnd.sample(["work", "sleep", "exercise", "social", "outdoors", "screen time"], k=2)
        mood = 3 + (1 if "outdoors" in tags or "exercise" in tags else 0) - (1 if "sleep" in tags else 0) + rnd.choice([-1, 0, 0, 1])
        mood = max(1, min(5, mood))
        emotions = rnd.sample(["calm", "anxious", "tired", "hopeful", "stressed", "content"], k=2)
        db.run("INSERT INTO mood_entries (user_id,day,mood,stress,energy,emotions,tags,created_at) VALUES (?,?,?,?,?,?,?,?)",
               (uid, day, mood, rnd.randint(2, 8), rnd.randint(2, 4), json.dumps(emotions), json.dumps(tags), day + " 09:00:00"))
    # Illustrative before/after stress ratings for "What helps you".
    for slug, pairs in {"box-breathing": [(8, 5), (7, 4), (6, 4), (7, 5)], "wind-down": [(6, 3), (5, 3)],
                        "body-scan": [(5, 5), (6, 5)], "grounding-54321": [(7, 5)]}.items():
        for k, (b, a) in enumerate(pairs):
            day = (date.today() - timedelta(days=3 + k * 4)).isoformat()
            db.run("INSERT INTO tool_sessions (user_id,tool_slug,stress_before,stress_after,created_at) VALUES (?,?,?,?,?)",
                   (uid, slug, b, a, day + " 19:00:00"))
    for t in ["Walk at lunch", "Phone away by 11pm"]:
        db.run("INSERT INTO goals (user_id,title,weekly_target) VALUES (?,?,3)", (uid, t))
    db.run("INSERT INTO journal_entries (user_id,kind,title_enc,body_enc) VALUES (?,?,?,?)",
           (uid, "free", security.encrypt("Demo entry"), security.encrypt("This is a demo account. Entries here are illustrative only.")))
    print(f"Demo account ready: {EMAIL}")


if __name__ == "__main__":
    main()
