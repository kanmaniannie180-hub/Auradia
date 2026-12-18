"""Precision@3 for text, vector and hybrid search: python -m app.rag.evaluate"""

import json
from pathlib import Path

from app.db.session import session_factory
from app.rag import search

QUERIES = Path(__file__).with_name("queries.tsv")


def run() -> dict:
    search.ingest()
    cases = [line.split("\t") for line in QUERIES.read_text(encoding="utf-8").splitlines()]
    methods = {"text": search.text_search, "vector": search.vector_search,
               "hybrid": search.hybrid_search}
    totals = dict.fromkeys(methods, 0.0)
    ceiling = 0.0
    with session_factory()() as session:
        for query, relevant in cases:
            wanted = set(relevant.split(","))
            ceiling += min(len(wanted), 3) / 3
            for name, method in methods.items():
                totals[name] += len(wanted & set(method(session, query)[:3])) / 3
    return {
        "queries": len(cases),
        "precision_at_3": {k: round(v / len(cases), 3) for k, v in totals.items()},
        "best_possible": round(ceiling / len(cases), 3),
        "labels_by": "Claude, not yet reviewed by a person",
        "vector_method": "TF-IDF + SVD (not a neural embedding)",
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
