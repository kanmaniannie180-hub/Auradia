"""Pure pattern functions: no database, no LLM. Every result carries its evidence."""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, tzinfo

MIN_WEEK_ENTRIES = 4
THEME_MIN_ENTRIES = 3
THEME_MIN_DAYS = 3
THEME_WINDOW_DAYS = 14
ACTIVITY_MIN_SAMPLES = 5
ACTIVITY_MIN_DIFF = 0.5


@dataclass(frozen=True)
class Record:
    id: str
    created_at: datetime  # timezone-aware
    mood: int
    activities: tuple[str, ...] = ()
    feeling: str | None = None


@dataclass(frozen=True)
class Insight:
    key: str
    type: str
    text: str
    stats: dict
    evidence_entry_ids: list[str] = field(default_factory=list)
    n: int = 0
    window: str = ""


def _mean(values: list[int]) -> float:
    return sum(values) / len(values)


def _between(records: list[Record], start: date, end: date, tz: tzinfo) -> list[Record]:
    return [r for r in records if start <= r.created_at.astimezone(tz).date() <= end]


def trend(records: list[Record], today: date, tz: tzinfo) -> Insight | None:
    this = _between(records, today - timedelta(days=6), today, tz)
    last = _between(records, today - timedelta(days=13), today - timedelta(days=7), tz)
    if len(this) < MIN_WEEK_ENTRIES or len(last) < MIN_WEEK_ENTRIES:
        return None
    now_avg, before_avg = _mean([r.mood for r in this]), _mean([r.mood for r in last])
    diff = now_avg - before_avg
    word = "about the same as" if abs(diff) < 0.3 else "higher than" if diff > 0 else "lower than"
    return Insight(
        key="trend",
        type="trend",
        text=(
            f"Your self-rated mood averaged {now_avg:.1f} over the last 7 days, "
            f"{word} the 7 days before ({before_avg:.1f})."
        ),
        stats={"this_week": round(now_avg, 2), "last_week": round(before_avg, 2)},
        evidence_entry_ids=[r.id for r in last + this],
        n=len(this) + len(last),
        window="last 14 days",
    )


def themes(records: list[Record], today: date, tz: tzinfo) -> list[Insight]:
    recent = _between(records, today - timedelta(days=THEME_WINDOW_DAYS - 1), today, tz)
    by_tag: dict[str, list[Record]] = defaultdict(list)
    for record in recent:
        for tag in record.activities:
            by_tag[tag].append(record)
    found = []
    for tag, rows in sorted(by_tag.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        days = len({r.created_at.astimezone(tz).date() for r in rows})
        if len(rows) < THEME_MIN_ENTRIES or days < THEME_MIN_DAYS:
            continue
        found.append(
            Insight(
                key=f"theme:{tag}",
                type="theme",
                text=(
                    f"{tag.capitalize()} came up in {len(rows)} entries across {days} days "
                    f"in the last {THEME_WINDOW_DAYS} days."
                ),
                stats={"tag": tag, "entries": len(rows), "days": days},
                evidence_entry_ids=[r.id for r in rows],
                n=len(rows),
                window=f"last {THEME_WINDOW_DAYS} days",
            )
        )
    return found


def helpful_activities(records: list[Record]) -> list[Insight]:
    found = []
    for tag in sorted({t for r in records for t in r.activities}):
        with_tag = [r for r in records if tag in r.activities]
        without = [r for r in records if tag not in r.activities]
        if min(len(with_tag), len(without)) < ACTIVITY_MIN_SAMPLES:
            continue
        a, b = _mean([r.mood for r in with_tag]), _mean([r.mood for r in without])
        if a - b < ACTIVITY_MIN_DIFF:
            continue
        found.append(
            Insight(
                key=f"activity:{tag}",
                type="helpful_activity",
                text=(
                    f"Higher mood ratings often appear together with {tag}: {a:.1f} with it "
                    f"({len(with_tag)} entries), {b:.1f} without ({len(without)})."
                ),
                stats={"tag": tag, "with": round(a, 2), "without": round(b, 2),
                       "n_with": len(with_tag), "n_without": len(without)},
                evidence_entry_ids=[r.id for r in with_tag],
                n=len(with_tag),
                window="all entries",
            )
        )
    return found


TENSE = {"stressed", "anxious"}
TENSE_MIN = 5
TENSE_SHARE = 0.6


def period(hour: int) -> str:
    if 5 <= hour < 12:
        return "morning"
    if 12 <= hour < 17:
        return "afternoon"
    return "evening" if 17 <= hour < 22 else "night"


def time_of_day(records: list[Record], today: date, tz: tzinfo) -> Insight | None:
    tense = [r for r in _between(records, today - timedelta(days=29), today, tz)
             if r.feeling in TENSE]
    if len(tense) < TENSE_MIN:
        return None
    by_period: dict[str, list[Record]] = defaultdict(list)
    for record in tense:
        by_period[period(record.created_at.astimezone(tz).hour)].append(record)
    name, rows = max(by_period.items(), key=lambda kv: (len(kv[1]), kv[0]))
    if len(rows) / len(tense) < TENSE_SHARE:
        return None
    return Insight(
        key="time_of_day",
        type="time_of_day",
        text=(f"{len(rows)} of your {len(tense)} stressed or anxious check-ins in the last "
              f"30 days were logged in the {name}."),
        stats={"period": name, "count": len(rows), "total": len(tense)},
        evidence_entry_ids=[r.id for r in rows],
        n=len(tense),
        window="last 30 days",
    )


DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def weekend(records: list[Record], today: date, tz: tzinfo) -> Insight | None:
    rows = [r for r in _between(records, today - timedelta(days=29), today, tz) if r.feeling]
    ends = [r for r in rows if r.created_at.astimezone(tz).weekday() >= 5]
    weeks = [r for r in rows if r.created_at.astimezone(tz).weekday() < 5]
    if len(ends) < 4 or len(weeks) < 4:
        return None
    a = sum(r.mood for r in ends) / len(ends)
    b = sum(r.mood for r in weeks) / len(weeks)
    if abs(a - b) < 0.5:
        return None
    word = "higher" if a > b else "lower"
    return Insight(
        key="weekend",
        type="weekend",
        text=(f"Your mood has been {word} at weekends: {a:.1f} against {b:.1f} on weekdays, "
              "out of 5, in the last 30 days."),
        stats={"weekend": round(a, 1), "weekday": round(b, 1)},
        evidence_entry_ids=[r.id for r in ends],
        n=len(rows),
        window="last 30 days",
    )


def tense_day(records: list[Record], today: date, tz: tzinfo) -> Insight | None:
    tense = [r for r in _between(records, today - timedelta(days=29), today, tz)
             if r.feeling in TENSE]
    if len(tense) < TENSE_MIN:
        return None
    by_day: dict[int, list[Record]] = defaultdict(list)
    for record in tense:
        by_day[record.created_at.astimezone(tz).weekday()].append(record)
    day, rows = max(by_day.items(), key=lambda kv: (len(kv[1]), -kv[0]))
    if len(rows) < 3 or len(rows) / len(tense) < 0.35:
        return None
    return Insight(
        key="weekday",
        type="weekday",
        text=(f"{len(rows)} of your {len(tense)} stressed or anxious check-ins in the last "
              f"30 days were on a {DAYS[day]}."),
        stats={"day": DAYS[day], "count": len(rows), "total": len(tense)},
        evidence_entry_ids=[r.id for r in rows],
        n=len(tense),
        window="last 30 days",
    )


def all_insights(records: list[Record], today: date, tz: tzinfo) -> list[Insight]:
    first = trend(records, today, tz)
    when = time_of_day(records, today, tz)
    days = (weekend(records, today, tz), tense_day(records, today, tz))
    headline = [i for i in (first, when, *days) if i]
    return headline + themes(records, today, tz) + helpful_activities(records)
