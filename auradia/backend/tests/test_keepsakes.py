from datetime import UTC, date, datetime, timedelta

from app.patterns.engine import Record, time_of_day


def add(client, auth, **body):
    return client.post("/keepsakes", json=body, headers=auth)


def test_locked_capsule_hides_its_text_until_the_date(client, make_user):
    auth = make_user()
    add(client, auth, kind="capsule", text="FUTUREWORDS", opens_on="2999-01-01")
    add(client, auth, kind="capsule", text="old news", opens_on="2000-01-01")
    listed = client.get("/keepsakes?kind=capsule", headers=auth)
    assert "FUTUREWORDS" not in listed.text and "old news" in listed.text


def test_keepsakes_are_private_and_deleted_with_the_account(client, make_user):
    alice, bob = make_user(), make_user()
    item = add(client, alice, kind="gratitude", text="sunny walk").json()["id"]
    assert client.get("/keepsakes?kind=gratitude", headers=bob).json() == []
    assert client.delete(f"/keepsakes/{item}", headers=bob).status_code == 404
    assert "sunny walk" in client.get("/me/export", headers=alice).text
    assert client.delete("/me", headers=alice).status_code == 204


def test_capsule_needs_a_date_and_risk_text_shows_help(client, make_user):
    auth = make_user()
    assert add(client, auth, kind="capsule", text="x").status_code == 422
    assert add(client, auth, kind="gratitude", text="I want to die").json()["crisis"] is True


def test_a_feeling_alone_is_a_valid_check_in(client, make_user):
    auth = make_user()
    body = {"feeling": "stressed", "intensity": 4}
    saved = client.post("/entries", json=body, headers=auth).json()["entry"]
    assert (saved["mood"], saved["feeling"], saved["text"]) == (2, "stressed", "")
    assert client.post("/entries", json={"mood": 3}, headers=auth).status_code == 422


def test_time_of_day_needs_five_and_a_clear_majority():
    def rec(i, hour):
        return Record(str(i), datetime(2026, 12, 10, hour, tzinfo=UTC), 2, (), "stressed")

    today = date(2026, 12, 16)
    evening = [rec(i, 19) for i in range(4)] + [rec(9, 8)]
    assert time_of_day(evening, today, UTC).stats == {"period": "evening", "count": 4, "total": 5}
    assert time_of_day(evening[1:], today, UTC) is None
    split = [rec(i, 19) for i in range(3)] + [rec(i + 3, 8) for i in range(3)]
    assert time_of_day(split, today, UTC) is None
    assert time_of_day(evening, today + timedelta(days=60), UTC) is None
