"""Insights and personalised recommendations, computed from the user's own data."""
import json
import random
from collections import Counter
from datetime import date, datetime, timedelta

from . import db
from .content import PROMPTS, TOOLS, TOOLS_BY_SLUG, FOCUS_AREAS, PROGRAMMES


def today() -> str:
    return date.today().isoformat()


def days_ago(n: int) -> str:
    return (date.today() - timedelta(days=n)).isoformat()


def mood_rows(uid: int, days: int):
    return db.all_("SELECT * FROM mood_entries WHERE user_id=? AND day>=? ORDER BY day, id",
                   (uid, days_ago(days - 1)))


def daily_series(uid: int, days: int) -> list[dict]:
    rows = mood_rows(uid, days)
    by_day: dict[str, list] = {}
    for r in rows:
        by_day.setdefault(r["day"], []).append(r)
    out = []
    for i in range(days - 1, -1, -1):
        d = days_ago(i)
        rs = by_day.get(d, [])
        out.append({
            "day": d,
            "mood": round(sum(r["mood"] for r in rs) / len(rs), 2) if rs else None,
            "stress": round(sum(r["stress"] for r in rs if r["stress"] is not None) / max(1, sum(1 for r in rs if r["stress"] is not None)), 1) if any(r["stress"] is not None for r in rs) else None,
        })
    return out


def summary(uid: int, days: int) -> dict:
    rows = mood_rows(uid, days)
    if not rows:
        return {"count": 0, "days": days}
    moods = [r["mood"] for r in rows]
    stresses = [r["stress"] for r in rows if r["stress"] is not None]
    emotions = Counter(e for r in rows for e in json.loads(r["emotions"]))
    checkin_days = len({r["day"] for r in rows})
    return {
        "days": days,
        "count": len(rows),
        "checkin_days": checkin_days,
        "avg_mood": round(sum(moods) / len(moods), 1),
        "avg_stress": round(sum(stresses) / len(stresses), 1) if stresses else None,
        "top_emotions": emotions.most_common(5),
        "patterns": tag_patterns(rows),
    }


def tag_patterns(rows) -> list[dict]:
    """Average mood on entries with vs without each tag.

    Only reported with enough data on both sides, and always phrased as a
    pattern ("tended to"), never as a cause.
    """
    out = []
    tags = Counter(t for r in rows for t in json.loads(r["tags"]))
    for tag, n in tags.items():
        with_t = [r["mood"] for r in rows if tag in json.loads(r["tags"])]
        without = [r["mood"] for r in rows if tag not in json.loads(r["tags"])]
        if len(with_t) < 3 or len(without) < 3:
            continue
        a, b = sum(with_t) / len(with_t), sum(without) / len(without)
        diff = round(a - b, 1)
        if abs(diff) >= 0.5:
            out.append({"tag": tag, "diff": diff, "n": len(with_t),
                        "text": f"On check-ins tagged “{tag}”, your mood tended to be "
                                f"{'higher' if diff > 0 else 'lower'} ({a:.1f} vs {b:.1f})."})
    return sorted(out, key=lambda p: -abs(p["diff"]))[:4]


def consistency(uid: int, days: int = 7) -> int:
    r = db.one("SELECT COUNT(DISTINCT day) c FROM mood_entries WHERE user_id=? AND day>=?", (uid, days_ago(days - 1)))
    return r["c"]


def goal_progress(uid: int) -> list[dict]:
    week_start = (date.today() - timedelta(days=date.today().weekday())).isoformat()
    goals = db.all_("SELECT * FROM goals WHERE user_id=? AND archived=0 ORDER BY id", (uid,))
    out = []
    for g in goals:
        done = db.all_("SELECT day FROM goal_checkins WHERE goal_id=? AND day>=?", (g["id"], week_start))
        days = {d["day"] for d in done}
        out.append({**dict(g), "done_week": len(days), "done_today": today() in days,
                    "pct": min(100, round(100 * len(days) / max(1, g["weekly_target"])))})
    return out


def one_insight(uid: int) -> str | None:
    s = summary(uid, 30)
    if s["count"] == 0:
        return None
    if s["patterns"]:
        return s["patterns"][0]["text"] + " Worth noticing — patterns aren't proof of cause."
    week = summary(uid, 7)
    prev = db.all_("SELECT mood FROM mood_entries WHERE user_id=? AND day>=? AND day<?", (uid, days_ago(13), days_ago(6)))
    if week["count"] >= 3 and len(prev) >= 3:
        pa = sum(r["mood"] for r in prev) / len(prev)
        d = week["avg_mood"] - pa
        if d >= 0.3:
            return f"Your average mood this week ({week['avg_mood']}) is a little higher than last week ({pa:.1f}). What's been helping?"
        if d <= -0.3:
            return f"This week has felt a bit heavier than last ({week['avg_mood']} vs {pa:.1f}). That's information, not failure — be gentle with yourself."
    if s["top_emotions"]:
        e, n = s["top_emotions"][0]
        return f"“{e.capitalize()}” is the feeling you've named most this month ({n} times)."
    return f"You've checked in on {s['checkin_days']} days this month. Every check-in adds to the picture."


# ------------------------------------------------------------- what helps me
# Self-reported stress (0–10) just before and just after an exercise.
# This measures how someone felt in the moment, not a lasting or causal effect,
# and the UI says so.
WORKS_MIN_SESSIONS = 2
WORKS_MIN_DROP = 1.0


def _effect(rows) -> dict | None:
    rated = [r for r in rows if r["stress_before"] is not None and r["stress_after"] is not None]
    if not rated:
        return None
    drops = [r["stress_before"] - r["stress_after"] for r in rated]
    n = len(rated)
    avg = round(sum(drops) / n, 1)
    last = rated[-1]
    return {
        "n": n, "avg_drop": avg,
        "avg_before": round(sum(r["stress_before"] for r in rated) / n, 1),
        "avg_after": round(sum(r["stress_after"] for r in rated) / n, 1),
        "improved": sum(1 for d in drops if d > 0),
        "last_before": last["stress_before"], "last_after": last["stress_after"],
        "works": n >= WORKS_MIN_SESSIONS and avg >= WORKS_MIN_DROP,
    }


def describe_effect(e: dict) -> str:
    if e["n"] == 1:
        return f"Last time, your stress went from {e['last_before']} to {e['last_after']}."
    if e["avg_drop"] > 0:
        return f"Your stress dropped by {e['avg_drop']:g} points on average across {e['n']} sessions."
    if e["avg_drop"] < 0:
        return f"Your stress rose by {abs(e['avg_drop']):g} points on average across {e['n']} sessions — this one may not suit you right now."
    return f"Your stress stayed about the same across {e['n']} sessions."


def tool_effect(uid: int, slug: str) -> dict | None:
    rows = db.all_("SELECT stress_before, stress_after FROM tool_sessions WHERE user_id=? AND tool_slug=? ORDER BY id", (uid, slug))
    e = _effect(rows)
    if e:
        e["text"] = describe_effect(e)
    return e


def what_helps(uid: int) -> dict:
    """Per-tool before/after effects, best first, plus an overall summary."""
    rows = db.all_("SELECT tool_slug, stress_before, stress_after FROM tool_sessions WHERE user_id=? ORDER BY id", (uid,))
    by_tool: dict[str, list] = {}
    for r in rows:
        by_tool.setdefault(r["tool_slug"], []).append(r)
    tools = []
    for slug, rs in by_tool.items():
        e = _effect(rs)
        if e and slug in TOOLS_BY_SLUG:
            t = TOOLS_BY_SLUG[slug]
            tools.append({**e, "slug": slug, "name": t["name"], "category": t["category"], "text": describe_effect(e)})
    tools.sort(key=lambda t: (-t["works"], -t["avg_drop"], -t["n"]))
    overall = _effect(rows)
    return {"tools": tools, "overall": overall, "works": [t for t in tools if t["works"]]}


def recommendations(user) -> list[dict]:
    """Rule-based, explainable suggestions. Each carries a 'why'."""
    uid = user["id"]
    focus = json.loads(user["focus_areas"]) or []
    activities = json.loads(user["activities"]) or []
    latest = db.one("SELECT * FROM mood_entries WHERE user_id=? AND day=? ORDER BY id DESC", (uid, today()))
    recs: list[dict] = []
    used: set[str] = set()

    def add_tool(slug, why):
        if slug in used:
            return
        t = TOOLS_BY_SLUG[slug]
        used.add(slug)
        recs.append({"kind": "tool", "title": t["name"], "minutes": t["minutes"], "href": f"/toolkit/{slug}",
                     "why": why, "category": t["category"]})

    # Tools this person has found helpful come first when today looks hard.
    proven = what_helps(uid)["works"]
    hard_day = latest is not None and ((latest["stress"] or 0) >= 6 or latest["mood"] <= 2)
    if proven and (hard_day or latest is None):
        best = proven[0]
        add_tool(best["slug"], f"This has helped you before — stress down {best['avg_drop']:g} points on average.")

    if latest:
        tags = json.loads(latest["tags"])
        if (latest["stress"] or 0) >= 7:
            add_tool("box-breathing", "Your stress was high at today's check-in.")
            add_tool("grounding-54321", "Helpful when stress feels loud.")
        if latest["mood"] <= 2:
            add_tool("emotion-naming", "Naming feelings can make a low day more manageable.")
            recs.append({"kind": "companion", "title": "Talk it through", "minutes": 5, "href": "/companion",
                         "why": "Sometimes it helps to put a heavy day into words.", "category": "Companion"})
        if "sleep" in tags:
            add_tool("wind-down", "You tagged sleep today.")
    hour = datetime.now().hour
    if hour >= 20 and "sleep" in focus:
        add_tool("wind-down", "It's evening, and better sleep is one of your focus areas.")
    for area in focus:
        for t in TOOLS:
            if area in t["helps"] and len(recs) < 4:
                add_tool(t["slug"], f"Helps with {FOCUS_AREAS.get(area, area).lower()}.")
                break
    area = random.Random(uid + date.today().toordinal()).choice(focus) if focus else "general"
    prompt = random.Random(date.today().toordinal()).choice(PROMPTS.get(area, PROMPTS["general"]))
    recs.append({"kind": "journal", "title": "Today's reflection", "minutes": 5,
                 "href": f"/journal/new?kind=prompt&area={area}", "why": prompt, "category": "Journal"})
    if "breathing" in activities and not any(r["category"] == "Breathing" for r in recs):
        add_tool("extended-exhale", "You said breathing exercises work for you.")
    return recs[:5]


def suggested_programme(user):
    focus = json.loads(user["focus_areas"]) or []
    enrolled = {r["programme_slug"] for r in db.all_("SELECT programme_slug FROM programme_enrolments WHERE user_id=?", (user["id"],))}
    for p in PROGRAMMES:
        if p["slug"] not in enrolled and p["area"] in focus:
            return p
    return next((p for p in PROGRAMMES if p["slug"] not in enrolled), None)
