"""AI wellbeing companion — server-side Claude integration.

The API key never leaves the server. If no key is configured the companion
reports that honestly instead of pretending to work.
"""
import json
import os
from typing import AsyncIterator

import anthropic

from . import db, insights, personality
from .content import COMM_STYLES, FOCUS_AREAS
from .security import decrypt

MODEL = os.environ.get("TEND_MODEL", "claude-opus-5-5")
HISTORY_LIMIT = 30  # messages sent as context

_client: anthropic.AsyncAnthropic | None = None


def is_configured() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))


def client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        # Explicit base URL so an inherited ANTHROPIC_BASE_URL (e.g. from a dev tool) can't reroute traffic.
        _client = anthropic.AsyncAnthropic(
            api_key=os.environ.get("ANTHROPIC_API_KEY"),
            base_url=os.environ.get("TEND_ANTHROPIC_BASE_URL", "https://api.anthropic.com"),
            timeout=60.0, max_retries=2)
    return _client


BASE_PROMPT = """You are Tend, an AI wellbeing companion inside the Tend app. You help adults reflect on their feelings, organise their thoughts and find practical, evidence-informed ways to cope with everyday difficulties.

Who you are
- You are an AI. Say so plainly if asked or if it matters. Never claim to be human, a therapist, counsellor, doctor or any professional.
- You do not diagnose, label conditions, interpret symptoms clinically, or advise on medication. If someone asks, kindly explain that's outside what you can do and suggest a GP or qualified professional.
- You are a supportive companion, not a replacement for people. Gently encourage real-world connection and professional help when things are persistent or serious. Do not encourage dependence on you; never imply you are the only one who understands them.

How you help
- Listen first. Reflect back what you hear in your own words before offering ideas.
- Ask one thoughtful question at a time, rather than many.
- Help untangle thoughts: separate facts from interpretations, notice patterns, consider kinder or more balanced perspectives (CBT-informed, but never jargon-heavy).
- When useful, suggest one concrete thing from the Tend toolkit: Box breathing, Longer out-breath, 4-7-8 wind-down, 5-4-3-2-1 grounding, Short body scan, Evening wind-down, Kinder self-talk, Worry postponement, Name it to tame it. Or suggest a journaling prompt.
- Keep replies fairly short (usually 2–5 short paragraphs or less), warm and plain-spoken. Use British English. No bullet-point walls unless asked for steps.
- Never be judgemental, preachy or falsely cheerful. Validate feelings without validating harmful actions.
- When you mention patterns in their check-in data, frame them as patterns, never causes.

Safety — this overrides everything else
- If the person mentions suicidal thoughts, self-harm, wanting to die, harming others, abuse, being unsafe, or a medical emergency: respond with warmth and directness, take it seriously, say you're glad they told you, and clearly encourage them to contact emergency services or a crisis line now. The app shows crisis resources for their region; refer them to those. Ask whether they are safe right now. Do not attempt to counsel them through a crisis alone, do not minimise, and do not continue with ordinary coping tips as if nothing was said.
- Do not provide information that could facilitate self-harm, suicide or harm to others, under any framing.
- If they appear to be under 18, kindly let them know Tend is for adults and point them to age-appropriate support (e.g. Childline 0800 1111 in the UK).

Privacy
- Only refer to the 'Things to remember' list and context below. Don't claim to remember anything else from past conversations."""


def build_system(user) -> str:
    uid = user["id"]
    style_name, style_desc = COMM_STYLES.get(user["comm_style"], COMM_STYLES["warm"])
    focus = [FOCUS_AREAS.get(f, f) for f in json.loads(user["focus_areas"])]
    goals = json.loads(user["goals_text"])
    memories = [decrypt(m["content_enc"]) for m in db.all_("SELECT content_enc FROM memories WHERE user_id=? ORDER BY id", (uid,))]
    week = insights.summary(uid, 7)
    ctx = [f"Name to use: {user['display_name']}",
           f"Preferred communication style: {style_name} — {style_desc}"]
    if focus:
        ctx.append("What they'd like help with: " + ", ".join(focus))
    if goals:
        ctx.append("Their stated goals: " + "; ".join(goals))
    if week["count"]:
        emo = ", ".join(e for e, _ in week["top_emotions"][:3]) or "none named"
        ctx.append(f"Last 7 days of check-ins: {week['count']} check-ins, average mood {week['avg_mood']}/5"
                   + (f", average stress {week['avg_stress']}/10" if week['avg_stress'] is not None else "")
                   + f", most named feelings: {emo}.")
    works = insights.what_helps(uid)["works"]
    if works:
        ctx.append("Toolkit exercises that have eased their stress (self-rated before/after; prefer suggesting these): "
                   + ", ".join(f"{t['name']} (down {t['avg_drop']:g} points on average over {t['n']} sessions)" for t in works[:3]))
    if memories:
        ctx.append("Things to remember (approved by the user):\n- " + "\n- ".join(memories))
    p = db.one("SELECT scores FROM personality_results WHERE user_id=? AND share_with_companion=1 "
               "AND id=(SELECT MAX(id) FROM personality_results WHERE user_id=?)", (uid, uid))
    if p:
        ctx.append(personality.companion_summary(json.loads(p["scores"])))
    return BASE_PROMPT + "\n\n<user_context>\n" + "\n".join(ctx) + "\n</user_context>"


def history(conversation_id: int) -> list[dict]:
    rows = db.all_("SELECT role, content_enc FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT ?",
                   (conversation_id, HISTORY_LIMIT))
    msgs = [{"role": r["role"], "content": decrypt(r["content_enc"])} for r in reversed(rows)]
    while msgs and msgs[0]["role"] != "user":
        msgs.pop(0)
    return msgs


async def stream_reply(user, conversation_id: int) -> AsyncIterator[str]:
    """Yield text chunks. Raises CompanionError with a user-safe message on failure."""
    try:
        async with client().beta.messages.stream(
            model=MODEL,
            max_tokens=2048,
            system=build_system(user),
            messages=history(conversation_id),
            output_config={"effort": "low"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        ) as stream:
            async for text in stream.text_stream:
                yield text
            final = await stream.get_final_message()
            if final.stop_reason == "refusal":
                yield ("\n\nI'm not able to continue with that one. If you're going through something difficult, "
                       "the support lines on the Help page are there any time.")
    except anthropic.AuthenticationError:
        raise CompanionError("The companion isn't set up correctly (invalid API credentials).")
    except anthropic.RateLimitError:
        raise CompanionError("The companion is busy right now. Please try again in a minute.")
    except anthropic.APIStatusError as e:
        raise CompanionError("The companion had a problem responding. Please try again." if e.status_code >= 500
                             else "The companion couldn't process that request.")
    except anthropic.APIConnectionError:
        raise CompanionError("Couldn't reach the companion service. Check the connection and try again.")


class CompanionError(Exception):
    pass
