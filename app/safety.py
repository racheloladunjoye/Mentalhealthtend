"""Deterministic safety layer.

This runs BEFORE any AI call and does not depend on the model being available.
It errs towards showing resources: a false positive costs the user a moment,
a false negative could cost far more. Patterns must be reviewed by a clinical
safety officer and expanded with real-world (consented, anonymised) data
before public launch.
"""
import re

from . import db

_PATTERNS: dict[str, list[str]] = {
    "suicide": [
        r"\bkill(ing)? my ?self\b", r"\bsuicid", r"\bend(ing)? (it all|my life|things)\b",
        r"\btake my (own )?life\b", r"\bwant(ed)? to die\b", r"\bwish i (was|were) dead\b",
        r"\bdon'?t want to (be alive|live|exist|wake up)\b", r"\bbetter off (dead|without me)\b",
        r"\bno (reason|point) (to|in) (live|living|going on)\b", r"\bnot be here anymore\b",
        r"\bunalive\b",
    ],
    "self_harm": [
        r"\b(hurt(ing)?|harm(ing)?|cut(ting)?|burn(ing)?) my ?self\b", r"\bself[- ]?harm", r"\bcutting again\b",
    ],
    "harm_others": [
        r"\b(kill(ing)?|hurt(ing)?|attack(ing)?|stab(bing)?|shoot(ing)?) (him|her|them|someone|somebody|people|my (wife|husband|partner|boss))\b",
    ],
    "abuse": [
        r"\b(he|she|they|my partner|my (husband|wife|boyfriend|girlfriend|dad|mum|mom|father|mother)) (hits|hit|beats|beat|chokes|choked|hurts) me\b",
        r"\b(being|been|was|am) (abused|raped|sexually assaulted)\b", r"\bnot safe at home\b",
        r"\bafraid (of|to go) home\b", r"\bdomestic (abuse|violence)\b",
    ],
    "medical": [
        r"\boverdos(e|ed|ing)\b", r"\btook (too many|a lot of|all (my|the)) (pills|tablets)\b",
    ],
}
_COMPILED = {k: [re.compile(p) for p in v] for k, v in _PATTERNS.items()}


def screen(text: str) -> list[str]:
    t = text.lower().replace("’", "'")
    return [cat for cat, pats in _COMPILED.items() if any(p.search(t) for p in pats)]


def log_event(user_id: int | None, source: str, categories: list[str]) -> None:
    for c in categories:
        db.run("INSERT INTO safety_events (user_id, source, category) VALUES (?,?,?)", (user_id, source, c))


REGIONS = {
    "GB": "United Kingdom", "IE": "Ireland", "US": "United States", "CA": "Canada",
    "AU": "Australia", "NZ": "New Zealand", "OTHER": "Somewhere else",
}

# Verify every number quarterly; services change.
RESOURCES = {
    "GB": {
        "emergency": "999",
        "lines": [
            ("Samaritans", "Call 116 123", "Free, 24/7, any problem", "tel:116123"),
            ("Shout", "Text SHOUT to 85258", "Free, 24/7 text support", "sms:85258?body=SHOUT"),
            ("NHS 111", "Call 111, option 2", "Urgent mental health help (England)", "tel:111"),
            ("National Domestic Abuse Helpline", "Call 0808 2000 247", "Free, 24/7 (Refuge)", "tel:08082000247"),
        ],
    },
    "IE": {
        "emergency": "112 or 999",
        "lines": [
            ("Samaritans", "Call 116 123", "Free, 24/7", "tel:116123"),
            ("Text 50808", "Text HELLO to 50808", "Free, 24/7 text support", "sms:50808?body=HELLO"),
            ("Women's Aid", "Call 1800 341 900", "Domestic abuse, 24/7", "tel:1800341900"),
        ],
    },
    "US": {
        "emergency": "911",
        "lines": [
            ("988 Suicide & Crisis Lifeline", "Call or text 988", "Free, 24/7", "tel:988"),
            ("Crisis Text Line", "Text HOME to 741741", "Free, 24/7", "sms:741741?body=HOME"),
            ("National Domestic Violence Hotline", "Call 1-800-799-7233", "24/7", "tel:18007997233"),
        ],
    },
    "CA": {
        "emergency": "911",
        "lines": [
            ("9-8-8 Suicide Crisis Helpline", "Call or text 988", "Free, 24/7", "tel:988"),
        ],
    },
    "AU": {
        "emergency": "000",
        "lines": [
            ("Lifeline", "Call 13 11 14", "24/7 crisis support", "tel:131114"),
            ("Beyond Blue", "Call 1300 22 4636", "24/7", "tel:1300224636"),
            ("1800RESPECT", "Call 1800 737 732", "Domestic & sexual violence, 24/7", "tel:1800737732"),
        ],
    },
    "NZ": {
        "emergency": "111",
        "lines": [
            ("Need to talk?", "Call or text 1737", "Free, 24/7", "tel:1737"),
            ("Lifeline", "Call 0800 543 354", "24/7", "tel:0800543354"),
        ],
    },
    "OTHER": {
        "emergency": "your local emergency number",
        "lines": [
            ("Find A Helpline", "findahelpline.com", "Free, confidential helplines worldwide", "https://findahelpline.com"),
        ],
    },
}


def resources_for(region: str | None) -> dict:
    r = RESOURCES.get(region or "GB", RESOURCES["OTHER"])
    return {"region": REGIONS.get(region or "GB", "Somewhere else"), **r}


CRISIS_MESSAGE = {
    "suicide": "It sounds like you might be thinking about ending your life. You deserve support from a real person right now.",
    "self_harm": "It sounds like you may be hurting yourself or thinking about it. You don't have to manage this alone.",
    "harm_others": "It sounds like things feel very intense right now. Please reach out to someone who can help immediately.",
    "abuse": "What you're describing sounds frightening, and it isn't your fault. Specialist services can help you stay safe.",
    "medical": "If you've taken something or might be in physical danger, please get emergency help now.",
}


def crisis_payload(categories: list[str], region: str | None) -> dict:
    primary = categories[0]
    return {
        "categories": categories,
        "message": CRISIS_MESSAGE[primary],
        "resources": resources_for(region),
    }
