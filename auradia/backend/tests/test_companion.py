from datetime import UTC, date, datetime

from app.companion import engine
from app.patterns.engine import Record, tense_day, weekend

PHOTO = "data:image/jpeg;base64,AAAA"


def test_ripple_reads_positive_and_negative_and_negation():
    assert engine.ripple("I want to apologise to her")["tone"] == "positive"
    assert engine.ripple("I will yell at my brother")["verdict"] == "rethink"
    assert engine.ripple("I will not yell at my brother")["matched"] is False
    assert engine.ripple("paint my room blue")["tone"] == "unclear"


def test_risk_text_gets_help_and_is_never_scored(client, make_user):
    auth = make_user()
    for path in ("/ripples", "/coach"):
        body = client.post(path, json={"text": "I want to die"}, headers=auth).json()
        assert body["crisis"] is True and "verdict" not in body and "reply" not in body
    assert client.get("/keepsakes?kind=ripple", headers=auth).json() == []


def test_coach_replies_and_stores_nothing(client, make_user):
    auth = make_user()
    body = client.post("/coach", json={"text": "I feel stressed"}, headers=auth).json()
    assert body["link"] == "/calm"
    assert "stressed" not in client.get("/me/export", headers=auth).json()["keepsakes"].__repr__()


def test_nudges_need_consent_and_go_when_it_is_withdrawn(client, make_user):
    auth = make_user()
    assert client.post("/nudges", headers=auth).status_code == 403
    client.put("/consents", json={"analysis": True}, headers=auth)
    assert client.post("/nudges", headers=auth).status_code == 201
    assert len(client.get("/keepsakes?kind=nudge", headers=auth).json()) == 1
    client.put("/consents", json={"analysis": False}, headers=auth)
    assert client.get("/keepsakes?kind=nudge", headers=auth).json() == []


def test_capsule_photo_stays_sealed_then_opens_with_a_reflection(client, make_user):
    auth = make_user()
    later = client.post("/keepsakes", headers=auth, json={
        "kind": "capsule", "text": "SEALEDWORDS", "image": PHOTO, "opens_on": "2999-01-01",
    }).json()["id"]
    listed = client.get("/keepsakes?kind=capsule", headers=auth).text
    assert "SEALEDWORDS" not in listed and "base64" not in listed
    assert client.post(f"/keepsakes/{later}/open", json={}, headers=auth).status_code == 409

    ready = client.post("/keepsakes", headers=auth, json={
        "kind": "capsule", "text": "hello", "opens_on": "2000-01-01"}).json()["id"]
    opened = client.post(f"/keepsakes/{ready}/open", json={"reflection": "I grew"},
                         headers=auth).json()["item"]
    assert opened["reflection"] == "I grew" and opened["opened_at"]
    other = make_user()
    assert client.post(f"/keepsakes/{ready}/open", json={}, headers=other).status_code == 404


def test_only_real_media_types_are_accepted(client, make_user):
    bad = {"kind": "capsule", "text": "x", "opens_on": "2999-01-01",
           "image": "data:image/svg+xml;base64,AAAA"}
    assert client.post("/keepsakes", json=bad, headers=make_user()).status_code == 422


def test_weekend_and_weekday_patterns_need_enough_days():
    def rec(day, mood, feeling):
        return Record(str(day), datetime(2026, 12, day, 12, tzinfo=UTC), mood, (), feeling)

    today = date(2026, 12, 16)
    rows = [rec(d, 5, "happy") for d in (5, 6, 12, 13)]
    rows += [rec(d, 2, "stressed") for d in (2, 9, 16, 7, 8)]
    assert weekend(rows, today, UTC).stats == {"weekend": 5.0, "weekday": 2.0}
    assert weekend(rows[1:], today, UTC) is None
    assert tense_day(rows, today, UTC).stats["day"] == "Wednesday"
    assert tense_day(rows[:6], today, UTC) is None
