"""Weekly reflection in four plain steps. Journal text is never an input."""

from datetime import date, tzinfo

from app.llm.gateway import Reflection
from app.patterns import engine


def collect_stats(records: list[engine.Record], today: date, tz: tzinfo) -> list[engine.Insight]:
    return engine.all_insights(records, today, tz)


def pick_themes(insights: list[engine.Insight], limit: int = 3) -> list[engine.Insight]:
    order = {"trend": 0, "helpful_activity": 1, "time_of_day": 2, "weekend": 2,
             "weekday": 2, "theme": 3}
    return sorted(insights, key=lambda i: (order[i.type], -i.n, i.key))[:limit]


def build_facts(
    picked: list[engine.Insight], memories: list[str], resources: list[dict]
) -> dict:
    return {
        "patterns": [i.text for i in picked],
        "approved_memories": memories,
        "resources": resources,
    }


def template(picked: list[engine.Insight], resources: list[dict]) -> Reflection:
    summary = " ".join(i.text for i in picked)[:900]
    return Reflection(
        summary=summary,
        questions=[
            "What is one moment from this week you would like more of?",
            "Is there something small that would make next week easier?",
        ],
        resource_ids=[r["id"] for r in resources],
    )
