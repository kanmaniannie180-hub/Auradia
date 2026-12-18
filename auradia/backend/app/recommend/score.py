"""score = rule match + interest similarity + smoothed helpfulness - recently shown"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Candidate:
    id: str
    tags: frozenset[str]


@dataclass(frozen=True)
class History:
    helpful: bool | None = None
    dismissed: bool = False
    recently_shown: bool = False


def helpfulness(item: Candidate, rated: list[tuple[frozenset[str], bool]]) -> float:
    """Share of similar rated items marked helpful, pulled towards 0.5, centred on 0."""
    similar = [ok for tags, ok in rated if tags & item.tags]
    return (sum(similar) + 1) / (len(similar) + 2) - 0.5


def rank(
    items: list[Candidate],
    interests: dict[str, int],
    history: dict[str, History],
    rated: list[tuple[frozenset[str], bool]],
) -> list[tuple[Candidate, float, str]]:
    total = sum(interests.values()) or 1
    out = []
    for item in items:
        past = history.get(item.id, History())
        if past.dismissed or past.helpful is False:
            continue
        matched = sorted(item.tags & interests.keys(), key=lambda t: (-interests[t], t))
        rule = 1.0 if matched else 0.0
        similarity = sum(interests[t] for t in matched) / total
        penalty = 0.5 if past.recently_shown else 0.0
        score = rule + similarity + helpfulness(item, rated) - penalty
        reason = (
            f"Matches what you have been writing about: {', '.join(matched[:3])}".replace("_", " ")
            if matched else "A general wellbeing resource"
        )
        out.append((item, score, reason))
    return sorted(out, key=lambda x: (-x[1], x[0].id))
