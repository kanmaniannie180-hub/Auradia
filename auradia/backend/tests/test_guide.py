import json

from app.llm import gateway
from app.llm.gateway import Reflection, reflect, verify
from app.rag.search import fuse
from app.recommend.score import Candidate, History, rank

ALL_ON = {"analysis": True, "memory": True, "external_llm": True}
TEMPLATE = Reflection(summary="Template.", questions=["a?", "b?"])
FACTS = {"patterns": ["Work came up in 3 entries."], "resources": [{"id": "sleep"}]}


def draft(summary="Work came up in 3 entries.", ids=()):
    return Reflection(summary=summary, questions=["a?", "b?"], resource_ids=list(ids))


def enable(client, auth, **consents):
    client.put("/consents", json=consents or ALL_ON, headers=auth)


def write_days(client, auth, monkeypatch, body="private words"):
    """Three entries tagged work on three different days."""
    from datetime import timedelta

    from sqlalchemy import update

    from app.db.models import Entry, now
    from app.db.session import session_factory

    ids = []
    for days_ago in range(3):
        payload = {"text": body, "mood": 3, "activities": ["work"]}
        ids.append(client.post("/entries", json=payload, headers=auth).json()["entry"]["id"])
        with session_factory()() as session:
            session.execute(update(Entry).where(Entry.id == ids[-1])
                            .values(created_at=now() - timedelta(days=days_ago)))
            session.commit()
    return ids


def test_rrf_rewards_agreement():
    assert fuse(["a", "b", "c"], ["b", "d", "a"])[:2] == ["b", "a"]


def test_feedback_changes_the_ranking():
    items = [Candidate("a", frozenset({"work"})), Candidate("b", frozenset({"sleep"}))]
    interests = {"work": 2, "sleep": 2}
    assert rank(items, interests, {}, [])[0][0].id == "a"
    liked = [(frozenset({"sleep"}), True)] * 3
    assert rank(items, interests, {}, liked)[0][0].id == "b"
    assert [r[0].id for r in rank(items, interests, {"a": History(dismissed=True)}, [])] == ["b"]


def test_dismissed_resource_does_not_return(client, make_user):
    auth = make_user()
    enable(client, auth)
    first = client.get("/recommendations", headers=auth).json()[0]["id"]
    url = f"/recommendations/{first}/feedback"
    assert client.post(url, json={"action": "dismiss"}, headers=auth).status_code == 204
    assert first not in [r["id"] for r in client.get("/recommendations", headers=auth).json()]


def test_verifier():
    assert verify(draft(), FACTS) is None
    assert "numbers" in verify(draft("You wrote 9 times."), FACTS)
    assert "resource" in verify(draft(ids=["made-up"]), FACTS)
    for bad in ("Work causes your low mood.", "This looks like depression."):
        assert "wording" in verify(draft(bad), FACTS)


def test_gateway_falls_back(monkeypatch):
    def boom(_):
        raise TimeoutError

    def never(_):
        raise AssertionError("provider must not be called without consent")

    assert reflect(FACTS, False, TEMPLATE, never) == (TEMPLATE, "template")
    assert reflect(FACTS, True, TEMPLATE, boom)[1] == "template"
    assert reflect(FACTS, True, TEMPLATE, lambda _: "not json")[1] == "template"
    wrong = draft("You wrote 40 times.").model_dump_json()
    assert reflect(FACTS, True, TEMPLATE, lambda _: wrong)[1] == "template"
    assert reflect(FACTS, True, TEMPLATE, lambda _: draft().model_dump_json())[1] == "llm"


def test_prompt_is_redacted():
    prompt = gateway.build_prompt({"approved_memories": ["mail me@x.com or +91 98765 43210"]})
    assert "me@x.com" not in prompt and "98765" not in prompt


def test_deleted_memory_or_entry_never_reaches_a_prompt(client, make_user, monkeypatch):
    prompts: list[str] = []

    def spy(prompt):
        prompts.append(prompt)
        return "{}"

    monkeypatch.setattr(gateway, "call_provider", spy)
    monkeypatch.setattr(gateway.get_settings(), "llm_api_key", "test")
    auth = make_user()
    enable(client, auth)
    ids = write_days(client, auth, monkeypatch, body="SECRETJOURNAL")
    note = client.post("/memories", json={"value": "PURPLEKITE"}, headers=auth).json()
    client.post("/memories/proposals", json={"key": "theme:work"}, headers=auth)

    assert client.post("/reflections", headers=auth).json()["source"] == "template"
    assert "PURPLEKITE" in prompts[-1] and "approved_memories" in prompts[-1]
    assert "SECRETJOURNAL" not in prompts[-1]

    client.delete(f"/memories/{note['id']}", headers=auth)
    client.delete(f"/entries/{ids[0]}", headers=auth)
    assert client.get("/memories", headers=auth).json() == []
    client.post("/entries", json={"text": "x", "mood": 3, "activities": ["work"]}, headers=auth)
    client.post("/reflections", headers=auth)
    facts = json.loads(prompts[-1].split("\n", 1)[1])
    assert facts["approved_memories"] == []


def test_memories_are_private_and_need_consent(client, make_user):
    alice, bob = make_user(), make_user()
    assert client.post("/memories", json={"value": "x"}, headers=alice).status_code == 403
    enable(client, alice)
    enable(client, bob)
    memory = client.post("/memories", json={"value": "I like tea"}, headers=alice).json()
    url = f"/memories/{memory['id']}"
    assert client.get("/memories", headers=bob).json() == []
    assert client.patch(url, json={"value": "y"}, headers=bob).status_code == 404
    assert client.delete(url, headers=bob).status_code == 404
    edited = client.patch(url, json={"value": "I like coffee"}, headers=alice).json()
    assert edited["value"] == "I like coffee"
    enable(client, alice, analysis=True)
    assert client.get("/memories", headers=alice).json() == []
