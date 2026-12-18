"""Rule-based Ripple, Coach and nudge replies. No model, no LLM."""

import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

import yaml

HERE = Path(__file__).parent
NEGATION = re.compile(r"\b(not|never|don't|do not|won't|without|instead of|stop)\s+(\w+\s+){0,3}$")
GOOD = re.compile(r"\b(help|thank|love|care|learn|rest|forgive|support|share|calm|kind|improve)")
BAD = re.compile(r"\b(hate|lie|cheat|steal|fight|destroy|break|drunk|revenge|skip|leave)")


@lru_cache
def _load(name: str) -> list[dict]:
    return yaml.safe_load((HERE / name).read_text(encoding="utf-8"))


def _find(rows: list[dict], text: str) -> dict | None:
    for row in rows:
        for pattern in row["match"]:
            hit = re.search(pattern, text)
            # "I will not yell at her" is not a plan to yell.
            if hit and not NEGATION.search(text[: hit.start()]):
                return row
    return None


def ripple(text: str) -> dict:
    cleaned = text.lower().replace("’", "'")
    row = _find(_load("ripple.yaml"), cleaned)
    if row:
        tone = {"go": "positive", "pause": "mixed", "rethink": "negative"}[row["verdict"]]
        return {"matched": True, "tone": tone,
                **{k: row[k] for k in ("verdict", "good", "risks", "advice", "question")}}
    good, bad = bool(GOOD.search(cleaned)), bool(BAD.search(cleaned))
    tone = "unclear" if good == bad else "positive" if good else "negative"
    return {
        "matched": False,
        "tone": tone,
        "verdict": {"positive": "go", "negative": "rethink", "unclear": "pause"}[tone],
        "good": ["It may meet a need you have right now"],
        "risks": ["I don't have a sample like this, so weigh it yourself"],
        "advice": "Picture tomorrow and next month. Who is affected, and could you undo it?",
        "question": "What would you tell a friend who was about to do this?",
    }


def coach(text: str, turn: int) -> dict:
    row = _find(_load("coach.yaml"), text.lower().replace("’", "'"))
    if row is None:
        return {"reply": "I only know a few kinds of feelings, so I may have missed yours. "
                         "Which word is closest: stressed, low, anxious, angry, tired or good?",
                "link": None}
    return {"reply": row["replies"][turn % len(row["replies"])], "link": row["link"]}


NUDGES = {
    "calming": ("/calm", [
        "Things have felt tense lately. A slow minute of breathing is here if you want it.",
        "You could let your shoulders drop for a moment.",
    ]),
    "reassuring": ("/coach", [
        "Some days have been heavy. You don't have to sort them out all at once.",
        "It is fine to go slowly today.",
    ]),
    "motivational": ("/ripple", [
        "Energy has looked low. One small step still counts.",
        "Pick the easiest thing and begin there.",
    ]),
    "celebratory": ("/gratitude", [
        "There have been good moments lately. Keep one before it fades.",
        "Something is going well. Notice what it is.",
    ]),
    "reflective": ("/mood", [
        "Your days have been mixed. What did the better ones have in common?",
        "What would you like more of this week?",
    ]),
    "corrective": ("/lessons", [
        "It's late. Big decisions may look different after sleep.",
        "Maybe the screen can rest now.",
    ]),
}


def nudge(feelings: list[str], hour: int, seen: int) -> dict:
    """Choose from the latest five feelings, newest first."""
    counts = Counter(feelings[:5])
    groups = {
        "calming": counts["stressed"] + counts["anxious"] + counts["angry"],
        "reassuring": counts["sad"],
        "motivational": counts["tired"],
        "celebratory": counts["happy"] + counts["grateful"] + counts["excited"] + counts["calm"],
    }
    kind, score = max(groups.items(), key=lambda kv: kv[1])
    if hour >= 23 or hour < 5:
        kind = "corrective"
    elif score < 2:
        kind = "reflective"
    link, messages = NUDGES[kind]
    return {"category": kind, "text": messages[seen % len(messages)], "link": link}
