import uuid

import pytest
from cryptography.exceptions import InvalidTag
from sqlalchemy import text

from app.core import crypto
from app.db.session import session_factory

SECRET = "a very private sentence about my landlord"


def write(client, auth, body=SECRET, mood=3, activities=()):
    payload = {"text": body, "mood": mood, "activities": list(activities)}
    return client.post("/entries", json=payload, headers=auth)


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_user_cannot_read_or_delete_another_users_data(client, make_user):
    alice, bob = make_user(), make_user()
    entry_id = write(client, alice).json()["entry"]["id"]
    assert client.get("/entries", headers=bob).json() == []
    assert client.get("/me/export", headers=bob).json()["entries"] == []
    assert client.delete(f"/entries/{entry_id}", headers=bob).status_code == 404
    assert len(client.get("/entries", headers=alice).json()) == 1


def test_deleted_data_cannot_be_recovered(client, make_user):
    auth = make_user()
    entry_id = write(client, auth).json()["entry"]["id"]
    write(client, auth)
    assert client.delete(f"/entries/{entry_id}", headers=auth).status_code == 204
    assert entry_id not in client.get("/me/export", headers=auth).text

    assert client.delete("/me", headers=auth).status_code == 204
    for path in ("/entries", "/me/export", "/consents", "/insights"):
        assert client.get(path, headers=auth).status_code == 401


def test_database_holds_no_plaintext(client, make_user):
    write(client, make_user())
    with session_factory()() as session:
        for table in ("users", "consents", "entries", "signals"):
            dump = session.execute(text(f"SELECT t::text FROM {table} t")).scalars().all()
            assert not any(SECRET in row or SECRET.encode().hex() in row for row in dump)


def test_ciphertext_is_bound_to_owner_and_record():
    user = str(uuid.uuid4())
    wrapped = crypto.new_wrapped_key(user)
    ciphertext, nonce = crypto.encrypt("hello", wrapped, user, "entry-1")
    assert crypto.decrypt(ciphertext, nonce, wrapped, user, "entry-1") == "hello"
    with pytest.raises(InvalidTag):
        crypto.decrypt(ciphertext, nonce, wrapped, user, "entry-2")


def test_consent_is_off_until_turned_on(client, make_user, queued):
    auth = make_user()
    assert not any(client.get("/consents", headers=auth).json().values())
    write(client, auth)
    assert queued == []
    assert client.get("/insights", headers=auth).status_code == 403

    client.put("/consents", json={"analysis": True}, headers=auth)
    entry_id = write(client, auth).json()["entry"]["id"]
    assert queued == [entry_id]


def test_risk_entry_is_saved_shows_help_and_skips_analysis(client, make_user, queued):
    auth = make_user()
    client.put("/consents", json={"analysis": True}, headers=auth)
    saved = write(client, auth, "I want to die").json()
    assert saved["crisis"] is True
    assert saved["resources"][0]["phone"][0] == "14416"
    assert queued == []
    assert len(client.get("/entries", headers=auth).json()) == 1


def test_errors_do_not_echo_journal_text(client, make_user):
    response = write(client, make_user(), mood=9)
    assert response.status_code == 422
    assert SECRET not in response.text


def test_minors_and_bad_logins_are_refused(client):
    body = {"email": "kid@example.com", "password": "correct horse", "is_adult": False}
    assert client.post("/auth/register", json=body).status_code == 422
    assert client.post("/auth/login", json=body).status_code == 401


def test_evidence_matches_the_insight(client, make_user):
    auth = make_user()
    client.put("/consents", json={"analysis": True}, headers=auth)
    for _ in range(3):
        write(client, auth, activities=["work"])
    # Three entries on one day is not a recurring theme.
    assert client.get("/insights", headers=auth).json()["status"] == "insufficient_data"
    assert client.get("/insights/theme:work/evidence", headers=auth).status_code == 404


def test_login_attempts_are_limited(client):
    body = {"email": "nobody@example.com", "password": "wrong password"}
    codes = [client.post("/auth/login", json=body).status_code for _ in range(12)]
    assert codes[:10] == [401] * 10 and codes[-1] == 429


def test_oversized_requests_are_refused(client, make_user):
    assert write(client, make_user(), "x" * 70_000).status_code == 413


def test_topics_come_from_the_text():
    from app.nlp.topics import detect

    assert detect("My boss moved the exam meeting, I slept badly") == ["work", "study", "sleep"]
    assert detect("The workshop was brunch themed") == []
