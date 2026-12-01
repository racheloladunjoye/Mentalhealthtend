"""Personality questionnaire — the Big Five (OCEAN) model.

Items: the 50-item IPIP Big-Five Factor Markers (Goldberg, 1992), which are in
the public domain (ipip.ori.org). Lightly anglicised. Each trait has 10 items,
roughly half reverse-keyed.

Scores are reported 0–100 as a position on the user's own answer scale. We do
NOT claim population percentiles: that needs a normed sample, which is a
post-MVP research task. Results describe tendencies, not types, and are never
presented as a diagnosis.
"""

SCALE = [(1, "Very inaccurate"), (2, "Moderately inaccurate"), (3, "Neither"), (4, "Moderately accurate"), (5, "Very accurate")]

# (trait, keyed +1 / -1, text)
ITEMS = [
    ("E", 1, "Am the life of the party."),
    ("A", -1, "Feel little concern for others."),
    ("C", 1, "Am always prepared."),
    ("N", 1, "Get stressed out easily."),
    ("O", 1, "Have a rich vocabulary."),
    ("E", -1, "Don't talk a lot."),
    ("A", 1, "Am interested in people."),
    ("C", -1, "Leave my belongings around."),
    ("N", -1, "Am relaxed most of the time."),
    ("O", -1, "Have difficulty understanding abstract ideas."),
    ("E", 1, "Feel comfortable around people."),
    ("A", -1, "Insult people."),
    ("C", 1, "Pay attention to details."),
    ("N", 1, "Worry about things."),
    ("O", 1, "Have a vivid imagination."),
    ("E", -1, "Keep in the background."),
    ("A", 1, "Sympathise with others' feelings."),
    ("C", -1, "Make a mess of things."),
    ("N", -1, "Seldom feel blue."),
    ("O", -1, "Am not interested in abstract ideas."),
    ("E", 1, "Start conversations."),
    ("A", -1, "Am not interested in other people's problems."),
    ("C", 1, "Get chores done right away."),
    ("N", 1, "Am easily disturbed."),
    ("O", 1, "Have excellent ideas."),
    ("E", -1, "Have little to say."),
    ("A", 1, "Have a soft heart."),
    ("C", -1, "Often forget to put things back in their proper place."),
    ("N", 1, "Get upset easily."),
    ("O", -1, "Do not have a good imagination."),
    ("E", 1, "Talk to a lot of different people at parties."),
    ("A", -1, "Am not really interested in others."),
    ("C", 1, "Like order."),
    ("N", 1, "Change my mood a lot."),
    ("O", 1, "Am quick to understand things."),
    ("E", -1, "Don't like to draw attention to myself."),
    ("A", 1, "Take time out for others."),
    ("C", -1, "Shirk my duties."),
    ("N", 1, "Have frequent mood swings."),
    ("O", 1, "Use difficult words."),
    ("E", 1, "Don't mind being the centre of attention."),
    ("A", 1, "Feel others' emotions."),
    ("C", 1, "Follow a schedule."),
    ("N", 1, "Get irritated easily."),
    ("O", 1, "Spend time reflecting on things."),
    ("E", -1, "Am quiet around strangers."),
    ("A", 1, "Make people feel at ease."),
    ("C", 1, "Am exacting in my work."),
    ("N", 1, "Often feel blue."),
    ("O", 1, "Am full of ideas."),
]

TRAIT_ORDER = ["O", "C", "E", "A", "N"]

TRAITS = {
    "O": {
        "name": "Openness", "subtitle": "Curiosity & imagination",
        "low": "Grounded and practical",  "high": "Curious and imaginative",
        "desc": {
            "low": "You tend to prefer the concrete and familiar. You trust what's proven, like clear answers, and keep your feet on the ground.",
            "mid": "You balance curiosity with practicality — open to new ideas when they're useful, comfortable with what already works.",
            "high": "You tend to be curious, imaginative and drawn to ideas. You enjoy reflecting, exploring possibilities and seeing things from new angles.",
        },
        "strengths": {"low": "Realistic, focused, dependable judgement", "mid": "Adaptable thinking that stays practical", "high": "Creativity, insight, comfort with complexity"},
        "care": {"low": "Change can feel unsettling — small experiments help.", "mid": "Notice which situations invite your curious side.",
                 "high": "Reflection can tip into overthinking — grounding exercises help bring you back."},
        "try": [("Kinder self-talk", "/toolkit/self-talk-reframe"), ("Guided journal prompt", "/journal/new?kind=prompt&area=self_awareness")],
    },
    "C": {
        "name": "Conscientiousness", "subtitle": "Organisation & follow-through",
        "low": "Flexible and spontaneous", "high": "Organised and dependable",
        "desc": {
            "low": "You tend to go with the flow. You're adaptable and spontaneous, and may find rigid structure or long-term plans hard to stick to.",
            "mid": "You can be organised when it matters, without needing everything planned — a workable mix of structure and flexibility.",
            "high": "You tend to be organised, reliable and goal-focused. You like plans, follow through, and notice details others miss.",
        },
        "strengths": {"low": "Flexibility, spontaneity, ease with change", "mid": "Reliability without rigidity", "high": "Discipline, reliability, persistence"},
        "care": {"low": "Tiny, specific goals work better than big ones.", "mid": "Routines help on busy weeks.",
                 "high": "High standards can become self-criticism — rest is productive too."},
        "try": [("Set a small goal", "/goals"), ("Evening wind-down", "/toolkit/wind-down")],
    },
    "E": {
        "name": "Extraversion", "subtitle": "Energy from people & activity",
        "low": "Reserved and reflective", "high": "Outgoing and energetic",
        "desc": {
            "low": "You tend to recharge with quiet and time alone. You often prefer depth to breadth — a few close people over a busy crowd.",
            "mid": "You're comfortable in company and on your own, and your energy depends on the situation (sometimes called ambiverted).",
            "high": "You tend to draw energy from people and activity. You're sociable, expressive and often the one who gets things going.",
        },
        "strengths": {"low": "Listening, focus, thoughtful connection", "mid": "Social flexibility", "high": "Warmth, enthusiasm, building connection"},
        "care": {"low": "Protect recovery time after social days — it's a need, not a flaw.", "mid": "Notice what actually refuels you this week.",
                 "high": "Quiet stretches can feel draining — plan small moments of connection."},
        "try": [("Talk it through", "/companion"), ("5-4-3-2-1 grounding", "/toolkit/grounding-54321")],
    },
    "A": {
        "name": "Agreeableness", "subtitle": "Warmth & cooperation",
        "low": "Direct and independent", "high": "Warm and compassionate",
        "desc": {
            "low": "You tend to be direct, sceptical and independent-minded. You're comfortable with disagreement and say what you think.",
            "mid": "You're considerate of others while still able to stand your ground when it counts.",
            "high": "You tend to be warm, trusting and caring. You feel others' emotions and work hard to keep the peace.",
        },
        "strengths": {"low": "Honesty, independence, clear boundaries", "mid": "Balanced care and assertiveness", "high": "Empathy, kindness, cooperation"},
        "care": {"low": "Others may hear bluntness as coldness — a little warmth goes far.", "mid": "Check you're giving yourself the same consideration you give others.",
                 "high": "It can be hard to say no — boundaries protect your kindness."},
        "try": [("Boundaries prompt", "/journal/new?kind=prompt&area=boundaries"), ("Name it to tame it", "/toolkit/emotion-naming")],
    },
    "N": {
        "name": "Emotional sensitivity", "subtitle": "How strongly you feel stress",
        "low": "Calm and steady", "high": "Sensitive and deeply feeling",
        "desc": {
            "low": "You tend to stay even-keeled. Stress usually washes over you, and you bounce back from setbacks fairly quickly.",
            "mid": "You feel stress and difficult emotions in a typical way — some days more than others.",
            "high": "You tend to feel things intensely, including worry and stress. That sensitivity often comes with depth and awareness of others.",
        },
        "strengths": {"low": "Resilience, composure under pressure", "mid": "Emotional awareness with steadiness", "high": "Emotional depth, sensitivity, early warning of what matters"},
        "care": {"low": "Steadiness can hide stress until it builds — regular check-ins help.", "mid": "Notice what tends to tip a day one way or the other.",
                 "high": "Calming tools work best as a daily habit, not just in hard moments."},
        "try": [("Box breathing", "/toolkit/box-breathing"), ("Worry postponement", "/toolkit/worry-time")],
    },
}


def score(answers: dict[int, int]) -> dict[str, int]:
    """answers: item index -> 1..5. Returns trait -> 0..100. Requires every item."""
    totals = {t: [] for t in TRAITS}
    for i, (trait, key, _) in enumerate(ITEMS):
        v = answers[i]
        totals[trait].append(v if key == 1 else 6 - v)
    return {t: round((sum(v) / len(v) - 1) / 4 * 100) for t, v in totals.items()}


def band(value: int) -> str:
    return "low" if value < 40 else "high" if value > 60 else "mid"


def describe(scores: dict[str, int]) -> list[dict]:
    out = []
    for t in TRAIT_ORDER:
        info, v = TRAITS[t], scores[t]
        b = band(v)
        out.append({"key": t, "value": v, "band": b, "name": info["name"], "subtitle": info["subtitle"],
                    "low": info["low"], "high": info["high"], "desc": info["desc"][b],
                    "strength": info["strengths"][b], "care": info["care"][b], "try": info["try"]})
    return out


def headline(scores: dict[str, int]) -> list[str]:
    """Up to three short descriptors from the traits furthest from the middle."""
    ranked = sorted(TRAIT_ORDER, key=lambda t: -abs(scores[t] - 50))
    words = []
    for t in ranked:
        b = band(scores[t])
        if b != "mid":
            words.append(TRAITS[t][b])
    return words[:3] or ["Balanced across all five traits"]


def companion_summary(scores: dict[str, int]) -> str:
    parts = [f"{TRAITS[t]['name']} {scores[t]}/100 ({TRAITS[t][band(scores[t])] if band(scores[t]) != 'mid' else 'middle range'})" for t in TRAIT_ORDER]
    return ("Big Five self-report (tendencies, not a diagnosis — use lightly, never label them): " + "; ".join(parts) + ".")
