"""Full-text and vector search over resources, fused by reciprocal rank."""

import re
from functools import lru_cache
from pathlib import Path

import yaml
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Resource
from app.db.session import session_factory
from app.rag.embed import Embedder

RESOURCES = Path(__file__).with_name("resources.yaml")
RRF_K = 60


def load_file() -> list[dict]:
    return yaml.safe_load(RESOURCES.read_text(encoding="utf-8"))


def document(row: dict) -> str:
    return f"{row['title']}. {row['summary']} {' '.join(row['tags'])}"


@lru_cache
def embedder() -> Embedder:
    return Embedder([document(r) for r in load_file()])


def ingest() -> int:
    rows = load_file()
    vectors = embedder()([document(r) for r in rows])
    with session_factory()() as session:
        for row, vector in zip(rows, vectors, strict=True):
            session.merge(Resource(**row, embedding=vector))
        session.commit()
    return len(rows)


def text_search(session: Session, query: str, limit: int = 10) -> list[str]:
    words = re.findall(r"[a-z]{3,}", query.lower())
    if not words:
        return []
    ts_query = func.websearch_to_tsquery("english", " or ".join(words))
    vector = func.to_tsvector(
        "english",
        Resource.title + " " + Resource.summary + " " + func.array_to_string(Resource.tags, " "),
    )
    stmt = (
        select(Resource.id)
        .where(vector.op("@@")(ts_query))
        .order_by(func.ts_rank(vector, ts_query).desc(), Resource.id)
        .limit(limit)
    )
    return list(session.scalars(stmt))


def vector_search(session: Session, query: str, limit: int = 10) -> list[str]:
    target = embedder()([query])[0]
    stmt = (
        select(Resource.id)
        .order_by(Resource.embedding.cosine_distance(target), Resource.id)
        .limit(limit)
    )
    return list(session.scalars(stmt))


def fuse(*rankings: list[str]) -> list[str]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for position, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1 / (RRF_K + position)
    return sorted(scores, key=lambda i: (-scores[i], i))


def hybrid_search(session: Session, query: str, limit: int = 3) -> list[str]:
    return fuse(text_search(session, query), vector_search(session, query))[:limit]


if __name__ == "__main__":
    print(f"ingested {ingest()} resources")
