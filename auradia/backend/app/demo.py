"""Create a demo account with 90 days of synthetic entries: python -m app.demo

Everything written here is invented and labelled as such.
"""

import random
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import delete, select

from app.api.entries import FEELINGS
from app.api.keepsakes import save
from app.companion import engine
from app.core import crypto, security
from app.db.models import Consent, Entry, User, new_id
from app.db.session import session_factory

EMAIL, PASSWORD = "demo@example.com", "demo-password"
ZONE = ZoneInfo("Asia/Kolkata")
LINES = {
    "work": ["Long review at work, lots to fix.", "Cleared my task list at work."],
    "study": ["Studied for two hours.", "Could not focus on revision."],
    "exercise": ["Went for a run.", "Did a short workout."],
    "friends": ["Had tea with a friend.", "Caught up with friends."],
    "sleep": ["Slept badly.", "Woke up rested."],
}


def rows(today: datetime, seed: int = 7) -> list[tuple[datetime, int, list[str], str]]:
    rng = random.Random(seed)
    out = []
    for days_ago in range(89, -1, -1):
        if rng.random() < 0.15:
            continue  # real journals have gaps
        tags = sorted(rng.sample(list(LINES), rng.choice([1, 1, 2])))
        mood = 3 + ("exercise" in tags) - (rng.random() < 0.3) + (days_ago < 7)
        when = today - timedelta(days=days_ago, minutes=rng.randrange(1, 300))
        text = "[Synthetic demo] " + " ".join(rng.choice(LINES[t]) for t in tags)
        out.append((when, max(1, min(5, int(mood))), tags, text))
    return out


def checkins(now: datetime, seed: int = 11) -> list[tuple[datetime, str, int]]:
    """Weekends lean happier, Wednesdays tense, and tense moments fall in the evening."""
    rng = random.Random(seed)
    local = now.astimezone(ZONE)
    out = []
    for days_ago in range(89, -1, -1):
        day = local - timedelta(days=days_ago)
        if day.weekday() >= 5:
            feeling, hour = rng.choice(["happy", "happy", "excited", "grateful", "calm"]), 11
        elif day.weekday() == 2:
            feeling, hour = rng.choice(["stressed", "stressed", "anxious"]), 19
        else:
            feeling = rng.choice(["calm", "neutral", "neutral", "tired", "happy", "sad",
                                  "anxious", "angry"])
            hour = 19 if feeling in ("anxious", "stressed") else rng.choice([9, 14, 18])
        when = day.replace(hour=hour, minute=rng.randrange(60))
        if when > local:
            when = local - timedelta(minutes=5)
        out.append((when.astimezone(UTC), feeling, rng.randrange(2, 6)))
    return out


GRATITUDE = [
    "Finished my project today.", "My plant has new leaves.", "Morning light through the window.",
    "A friend messaged just to say hello.", "Woke up early and felt fresh.",
    "Watched the stars for a while.", "Amma made my favourite food.", "A good long walk.",
]


def main() -> None:
    with session_factory()() as session:
        session.execute(delete(User).where(User.email == EMAIL))
        user_id = new_id()
        user = User(
            id=user_id,
            email=EMAIL,
            password_hash=security.hash_password(PASSWORD),
            wrapped_data_key=crypto.new_wrapped_key(user_id),
        )
        session.add(user)
        session.flush()
        session.add(Consent(user_id=user_id, purpose="analysis", granted=True))

        now = datetime.now(UTC)
        activity = rows(now)
        for i, (when, feeling, intensity) in enumerate(checkins(now)):
            _, _, tags, text = activity[i % len(activity)]
            entry_id = new_id()
            ciphertext, nonce = crypto.encrypt(text, user.wrapped_data_key, user_id, entry_id)
            session.add(Entry(id=entry_id, user_id=user_id, ciphertext=ciphertext, nonce=nonce,
                              mood=FEELINGS[feeling], activities=tags, created_at=when,
                              feeling=feeling, intensity=intensity,
                              source="voice" if i % 17 == 0 else None))

        def keep(kind: str, doc: dict, days_ago: int, opens_in: int | None = None) -> None:
            opens = None if opens_in is None else (now + timedelta(days=opens_in)).date()
            save(session, user, kind, doc, opens, now - timedelta(days=days_ago))

        for i, text in enumerate(GRATITUDE):
            keep("gratitude", {"text": f"[Synthetic demo] {text}"}, i * 3)
        keep("capsule", {"text": "[Synthetic demo] You kept going. Well done.",
                         "title": "After exams", "feeling": "calm", "tags": ["Growth"]}, 20, 30)
        keep("capsule", {"text": "[Synthetic demo] Believe in yourself.", "title": "A note",
                         "feeling": "calm", "tags": ["Hope"]}, 160, -1)
        keep("capsule", {"text": "[Synthetic demo] Rest more and worry less.",
                         "feeling": "happy", "tags": ["Reflection"],
                         "opened_at": (now - timedelta(days=40)).isoformat()}, 200, -60)
        for i, feelings in enumerate((["stressed"] * 3, ["happy"] * 3, ["tired"] * 3)):
            keep("nudge", engine.nudge(feelings, 14, i), 2 + i * 4)
        for i, text in enumerate(("I want to apologise to my friend", "I want to shout at them")):
            keep("ripple", {"text": f"[Synthetic demo] {text}", **engine.ripple(text)}, 1 + i * 5)
        session.commit()
        total = len(session.scalars(select(Entry.id).where(Entry.user_id == user_id)).all())
    print(f"Demo account {EMAIL} / {PASSWORD}: {total} synthetic entries")


if __name__ == "__main__":
    main()
