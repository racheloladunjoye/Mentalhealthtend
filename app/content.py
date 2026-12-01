"""Product content catalogue: focus areas, emotions, prompts, tools, programmes, plans.

This is editorial content (like copy), not user data. Before launch it should
be reviewed by a qualified clinician / psychologist.
"""

FOCUS_AREAS = {
    "stress": "Managing stress",
    "anxiety": "Anxious thoughts",
    "low_mood": "Low mood",
    "sleep": "Better sleep",
    "confidence": "Confidence & self-esteem",
    "burnout": "Burnout & overwhelm",
    "loneliness": "Feeling lonely",
    "self_talk": "Kinder self-talk",
    "boundaries": "Boundaries & relationships",
    "self_awareness": "Understanding myself",
    "habits": "Healthier habits",
    "motivation": "Motivation & focus",
}

COMM_STYLES = {
    "warm": ("Warm & gentle", "Soft, encouraging, takes things slowly."),
    "direct": ("Clear & direct", "Concise, practical, gets to the point."),
    "curious": ("Curious & reflective", "Asks good questions, helps you think."),
    "light": ("Light & upbeat", "Friendly, a touch of humour where it fits."),
}

ACTIVITIES = {
    "breathing": "Breathing exercises",
    "journaling": "Writing things down",
    "talking": "Talking things through",
    "movement": "Movement & walks",
    "mindfulness": "Mindfulness",
    "structure": "Plans & small goals",
}

EMOTIONS = {
    "pleasant": ["calm", "grateful", "hopeful", "content", "proud", "connected", "energised", "relieved", "joyful"],
    "unpleasant": ["anxious", "stressed", "sad", "frustrated", "lonely", "overwhelmed", "tired", "irritable", "numb", "ashamed"],
}

TAGS = ["work", "study", "sleep", "exercise", "social", "family", "relationship", "money",
        "health", "weather", "alone time", "outdoors", "screen time", "caffeine", "alcohol"]

MOOD_LABELS = {1: "Very low", 2: "Low", 3: "Okay", 4: "Good", 5: "Great"}

JOURNAL_KINDS = {
    "free": ("Free write", "Whatever's on your mind."),
    "prompt": ("Guided prompt", "A question to start from."),
    "gratitude": ("Gratitude", "Three things, big or small."),
    "thought_record": ("Thought record", "Untangle a difficult thought."),
    "reflection": ("Daily reflection", "Look back on today."),
}

PROMPTS = {
    "stress": ["What is one thing that's within your control today, and one thing that isn't?",
               "If your stress could speak, what would it be asking you for?"],
    "anxiety": ["What's the worry, in one sentence? What would you tell a friend who had it?",
                "What's the most likely outcome — not the worst, not the best?"],
    "low_mood": ["What's one small thing that felt slightly okay today?",
                 "When did you last feel a little lighter? What was different?"],
    "confidence": ["Write about a time you handled something harder than you expected.",
                   "What would you attempt this week if you trusted yourself a bit more?"],
    "self_awareness": ["What emotion showed up most today? Where did you notice it in your body?",
                       "What do you need more of right now, and less of?"],
    "boundaries": ["Where did you say yes this week when you meant no?",
                   "What would a kind, clear boundary sound like in that situation?"],
    "burnout": ["What drained you this week? What restored you, even slightly?",
                "If you could drop one obligation without consequence, which would it be?"],
    "loneliness": ["Who's someone you'd like to feel closer to? What's one small way to reach out?",
                   "Describe a moment recently when you felt even slightly connected."],
    "general": ["What's taking up the most space in your head right now?",
                "What would make tomorrow 5% better?",
                "What are you proud of that nobody else noticed?"],
}

TOOLS = [
    {"slug": "box-breathing", "name": "Box breathing", "category": "Breathing", "minutes": 3,
     "kind": "breathing", "pattern": [["Breathe in", 4], ["Hold", 4], ["Breathe out", 4], ["Hold", 4]],
     "cycles": 6, "helps": ["stress", "anxiety", "motivation"],
     "summary": "A steady four-count rhythm that helps settle a racing mind.",
     "about": "Used by everyone from athletes to emergency workers, an even rhythm gives your attention a simple anchor."},
    {"slug": "extended-exhale", "name": "Longer out-breath", "category": "Breathing", "minutes": 2,
     "kind": "breathing", "pattern": [["Breathe in", 4], ["Breathe out", 6]], "cycles": 10,
     "helps": ["anxiety", "stress", "sleep"],
     "summary": "Breathing out for longer than you breathe in — a gentle way to downshift.",
     "about": "A slower exhale is associated with a calmer state. Keep it comfortable; never strain."},
    {"slug": "478-breathing", "name": "4-7-8 wind-down", "category": "Breathing", "minutes": 2,
     "kind": "breathing", "pattern": [["Breathe in", 4], ["Hold", 7], ["Breathe out", 8]], "cycles": 4,
     "helps": ["sleep", "anxiety"],
     "summary": "A slow, sleepy rhythm for the end of the day.",
     "about": "If the hold feels uncomfortable, shorten it. The point is ease, not effort."},
    {"slug": "grounding-54321", "name": "5-4-3-2-1 grounding", "category": "Grounding", "minutes": 4,
     "kind": "grounding", "helps": ["anxiety", "stress", "low_mood"],
     "summary": "Use your senses to come back to the room you're in.",
     "steps": [["5", "things you can see"], ["4", "things you can feel or touch"],
               ["3", "things you can hear"], ["2", "things you can smell"], ["1", "thing you can taste — or one kind thing to say to yourself"]]},
    {"slug": "body-scan", "name": "Short body scan", "category": "Mindfulness", "minutes": 5,
     "kind": "steps", "helps": ["stress", "sleep", "self_awareness", "burnout"],
     "summary": "Move your attention slowly through your body, noticing without fixing.",
     "steps": [["Settle", "Find a comfortable position. Let your eyes close or soften your gaze.", 30],
               ["Feet & legs", "Notice your feet, then your legs. Warmth, pressure, tingling — or nothing at all.", 45],
               ["Back & belly", "Notice your back against the chair or floor, and your belly rising and falling.", 45],
               ["Hands & arms", "Notice your hands. Let them be heavy.", 40],
               ["Shoulders & jaw", "Notice your shoulders and jaw. If they want to soften, let them.", 45],
               ["Whole body", "Hold your whole body in awareness for a few breaths.", 40],
               ["Return", "Gently notice the room around you. Take your time.", 20]]},
    {"slug": "wind-down", "name": "Evening wind-down", "category": "Sleep", "minutes": 6,
     "kind": "steps", "helps": ["sleep", "burnout", "stress"],
     "summary": "A short routine to close the day and quiet your mind before bed.",
     "steps": [["Dim the day", "Lower the lights and put your phone face-down after this.", 20],
               ["Park tomorrow", "Think of the one thing tomorrow needs from you. Picture writing it down and closing the notebook.", 45],
               ["Release the shoulders", "Lift your shoulders to your ears, hold, and let them drop. Twice more.", 30],
               ["Three good things", "Recall three moments from today that were okay, or better.", 60],
               ["Slow breathing", "Breathe in for 4, out for 6. Let the rhythm get slower on its own.", 90],
               ["Permission to rest", "You've done enough for today. Rest is allowed.", 20]]},
    {"slug": "self-talk-reframe", "name": "Kinder self-talk", "category": "Self-talk", "minutes": 5,
     "kind": "reframe", "helps": ["self_talk", "confidence", "low_mood", "anxiety"],
     "summary": "Catch a harsh inner voice and find a fairer, kinder way to say it.",
     "fields": [["thought", "What's the harsh thing you're telling yourself?"],
                ["evidence", "Is it completely true? What doesn't fit?"],
                ["friend", "What would you say to a friend who thought this?"],
                ["reframe", "A fairer, kinder version for yourself:"]]},
    {"slug": "worry-time", "name": "Worry postponement", "category": "Anxiety", "minutes": 3,
     "kind": "reframe", "helps": ["anxiety", "sleep", "stress"],
     "summary": "Write the worry down and give it an appointment later — so it doesn't run your whole day.",
     "fields": [["thought", "What's the worry?"],
                ["evidence", "Is there something you can do about it now? If yes, what's the first small step?"],
                ["friend", "When will you come back to it? (e.g. 6pm, for 15 minutes)"],
                ["reframe", "Something to turn your attention to until then:"]]},
    {"slug": "emotion-naming", "name": "Name it to tame it", "category": "Emotional regulation", "minutes": 3,
     "kind": "steps", "helps": ["self_awareness", "anxiety", "stress", "low_mood"],
     "summary": "Putting a precise name on a feeling can make it feel more manageable.",
     "steps": [["Pause", "Stop for a moment. Take one slow breath.", 15],
               ["Notice", "Where do you feel this in your body? Chest, throat, stomach, shoulders?", 30],
               ["Name", "Try a precise word: not just 'bad' — maybe disappointed, embarrassed, uneasy, resentful.", 40],
               ["Allow", "Say to yourself: 'I'm feeling ___, and that makes sense.'", 30],
               ["Ask", "What does this feeling need? Rest, reassurance, action, or simply time?", 40]]},
]
TOOLS_BY_SLUG = {t["slug"]: t for t in TOOLS}

PROGRAMMES = [
    {"slug": "steady-7", "name": "Steadier in 7 days", "area": "stress", "tier": "free",
     "summary": "A gentle week of small practices to lower everyday stress.",
     "days": [
         ("Notice your baseline", "Do a check-in morning and evening. No judgement — just noticing.", "/mood"),
         ("One breath tool", "Try box breathing once when you feel tension rise.", "/toolkit/box-breathing"),
         ("Find the pressure points", "Journal: what's within your control this week, and what isn't?", "/journal/new?kind=prompt&area=stress"),
         ("Move a little", "A 10-minute walk, ideally outside. Notice three things on the way.", None),
         ("Park the worries", "Try worry postponement for one recurring worry.", "/toolkit/worry-time"),
         ("Close the day well", "Use the evening wind-down before bed.", "/toolkit/wind-down"),
         ("Look back", "Visit your progress page and write one reflection on the week.", "/progress"),
     ]},
    {"slug": "quiet-confidence", "name": "Quiet confidence", "area": "confidence", "tier": "premium",
     "summary": "Ten days to build a more balanced, kinder view of yourself.",
     "days": [
         ("Spot the critic", "Notice one harsh thing you say to yourself today. Just notice.", None),
         ("Talk back kindly", "Use the kinder self-talk tool on that thought.", "/toolkit/self-talk-reframe"),
         ("Evidence file", "Journal three things you handled well recently.", "/journal/new?kind=prompt&area=confidence"),
         ("A small stretch", "Do one thing slightly outside your comfort zone.", None),
         ("Values check", "Journal: what matters to you, regardless of what others think?", "/journal/new?kind=free"),
         ("Receive it", "When someone compliments you today, just say thank you.", None),
         ("Name your strengths", "Ask the companion to help you reflect on your strengths.", "/companion"),
         ("Another stretch", "Say what you actually think in one conversation.", None),
         ("Boundaries", "Journal about one place you'd like a clearer boundary.", "/journal/new?kind=prompt&area=boundaries"),
         ("Look back", "Reflect on what changed — even slightly.", "/progress"),
     ]},
    {"slug": "rest-reset", "name": "Rest reset", "area": "sleep", "tier": "premium",
     "summary": "Seven evenings of habits that make rest a little easier.",
     "days": [
         ("Track it", "Tag 'sleep' in tomorrow's check-in if it was a factor.", "/mood"),
         ("Wind down", "Try the evening wind-down routine.", "/toolkit/wind-down"),
         ("Screen sunset", "Phone away 30 minutes before bed.", None),
         ("4-7-8 in bed", "Try 4-7-8 breathing once you're lying down.", "/toolkit/478-breathing"),
         ("Worry appointment", "Give tomorrow's worries an appointment earlier in the evening.", "/toolkit/worry-time"),
         ("Morning light", "Get outside within an hour of waking, even briefly.", None),
         ("Look back", "Check whether your mood patterns differ on better-sleep days.", "/progress"),
     ]},
]
PROGRAMMES_BY_SLUG = {p["slug"]: p for p in PROGRAMMES}

# Entitlements: enforced server-side. Billing provider not yet connected.
PLANS = {
    "free": {"name": "Free", "companion_daily": 15, "insight_days": 7, "programmes": {"free"}, "goals_max": 3},
    "premium": {"name": "Premium", "companion_daily": 150, "insight_days": 365, "programmes": {"free", "premium"}, "goals_max": 50},
}
