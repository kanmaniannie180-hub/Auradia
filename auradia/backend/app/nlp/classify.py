import logging
from functools import lru_cache
from pathlib import Path

import numpy as np

from app.api.deps import has_consent
from app.core import crypto
from app.core.config import get_settings
from app.db.models import Entry, Signal, User
from app.db.session import session_factory
from app.nlp import topics
from app.safety import gate

log = logging.getLogger("auradia")


@lru_cache
def load_model() -> dict | None:
    path = Path(get_settings().model_path)
    if not path.exists():
        return None
    import joblib

    # joblib files can execute code: only ever load a model you trained yourself.
    return joblib.load(path)


def predict(model: dict, text: str) -> tuple[dict[str, float], list[str]]:
    probs = model["pipeline"].predict_proba([text])[0]
    temperature = np.array(model.get("temperature", [1.0] * len(probs)))
    clipped = np.clip(probs, 1e-7, 1 - 1e-7)
    probs = 1 / (1 + np.exp(-np.log(clipped / (1 - clipped)) / temperature))
    labels = model["labels"]
    scores = {name: round(float(p), 4) for name, p in zip(labels, probs, strict=True)}
    cutoffs = dict(zip(labels, model["thresholds"], strict=True))
    return scores, [name for name in labels if scores[name] >= cutoffs[name]]


def classify_entry(entry_id: str) -> None:
    """Store topics, and emotions when a model is available."""
    model = load_model()
    with session_factory()() as session:
        entry = session.get(Entry, entry_id)
        # Re-checked here: the entry or the consent may be gone since it was queued.
        if entry is None or not has_consent(session, entry.user_id, "analysis"):
            return
        user = session.get(User, entry.user_id)
        text = crypto.decrypt(
            entry.ciphertext, entry.nonce, user.wrapped_data_key, user.id, entry.id
        )
        if gate.is_risk(text):
            return
        scores, emotions = predict(model, text) if model and text.strip() else ({}, [])
        session.merge(
            Signal(
                entry_id=entry.id,
                emotion_scores=scores,
                emotions=emotions,
                topics=topics.detect(text),
                model_version=model["version"] if model else "topics-only",
            )
        )
        session.commit()
