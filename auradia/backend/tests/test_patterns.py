"""Expected values are worked out by hand."""

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.patterns.engine import Record, helpful_activities, themes, trend

TODAY = date(2026, 12, 16)
IST = ZoneInfo("Asia/Kolkata")


def rec(i, days_ago, mood=3, tags=(), hour=12):
    day = TODAY - timedelta(days=days_ago)
    return Record(str(i), datetime(day.year, day.month, day.day, hour, tzinfo=UTC), mood, tags)


def test_trend_compares_two_weeks():
    last = [rec(i, 7 + i, mood=2) for i in range(4)]
    this = [rec(10 + i, i, mood=m) for i, m in enumerate([4, 4, 3, 5])]
    result = trend(last + this, TODAY, UTC)
    assert result.stats == {"this_week": 4.0, "last_week": 2.0}
    assert result.n == 8
    assert "higher than" in result.text


def test_trend_abstains_with_three_entries_in_a_week():
    rows = [rec(i, 7 + i) for i in range(3)] + [rec(10 + i, i) for i in range(5)]
    assert trend(rows, TODAY, UTC) is None


def test_theme_needs_three_different_days():
    same_day = [rec(i, 1, tags=("work",)) for i in range(5)]
    assert themes(same_day, TODAY, UTC) == []
    spread = [rec(i, i, tags=("work",)) for i in range(3)]
    assert themes(spread, TODAY, UTC)[0].evidence_entry_ids == ["0", "1", "2"]


def test_theme_ignores_old_entries_and_handles_gaps():
    rows = [rec(1, 0, tags=("study",)), rec(2, 6, tags=("study",)), rec(3, 14, tags=("study",))]
    assert themes(rows, TODAY, UTC) == []


def test_days_follow_the_users_timezone():
    # 20:00 UTC is 01:30 the next day in India.
    rows = [rec(1, 3, tags=("sleep",), hour=10), rec(2, 3, tags=("sleep",), hour=20),
            rec(3, 2, tags=("sleep",), hour=10)]
    assert themes(rows, TODAY, UTC) == []
    assert themes(rows, TODAY, IST) == []  # 13th, 14th, 14th: still two days
    rows[2] = rec(3, 1, tags=("sleep",), hour=10)
    assert themes(rows, TODAY, IST)[0].stats["days"] == 3


def test_deleted_entry_leaves_no_trace():
    rows = [rec(i, i, tags=("work",)) for i in range(4)]
    remaining = [r for r in rows if r.id != "2"]
    assert themes(remaining, TODAY, UTC)[0].evidence_entry_ids == ["0", "1", "3"]


def test_helpful_activity_needs_samples_on_both_sides():
    with_it = [rec(i, i, mood=4, tags=("exercise",)) for i in range(5)]
    without = [rec(10 + i, i, mood=3) for i in range(5)]
    result = helpful_activities(with_it + without)[0]
    assert (result.stats["with"], result.stats["without"], result.n) == (4.0, 3.0, 5)
    assert "cause" not in result.text
    assert helpful_activities(with_it + without[:4]) == []
