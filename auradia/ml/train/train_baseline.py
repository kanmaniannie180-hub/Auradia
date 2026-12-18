"""TF-IDF + logistic regression on GoEmotions, mapped to nine labels.

Thresholds are chosen on the dev split only. Test is used once, for the report.
"""

import csv
import json
import sys
import urllib.request
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.nlp.labels import LABELS, group  # noqa: E402

RAW = ROOT / "ml" / "data" / "raw"
URL = "https://raw.githubusercontent.com/google-research/google-research/master/goemotions/data/"


def load(split: str) -> tuple[list[str], np.ndarray]:
    path = RAW / f"{split}.tsv"
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL + path.name, path)
    with path.open(encoding="utf-8") as f:
        rows = list(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    return [r[0] for r in rows], np.array([group([int(i) for i in r[1].split(",")]) for r in rows])


def ece(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    """Expected calibration error for one label."""
    idx = np.minimum((p * bins).astype(int), bins - 1)
    return float(
        sum(
            (idx == b).mean() * abs(y[idx == b].mean() - p[idx == b].mean())
            for b in range(bins)
            if (idx == b).any()
        )
    )


def main() -> None:
    (x_train, y_train), (x_dev, y_dev), (x_test, y_test) = (
        load(s) for s in ("train", "dev", "test")
    )
    pipeline = Pipeline(
        [
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
            ("clf", OneVsRestClassifier(LogisticRegression(C=2.0, max_iter=1000))),
        ]
    ).fit(x_train, y_train)

    grid = np.arange(0.05, 0.9, 0.01)
    def logit(p):
        p = np.clip(p, 1e-7, 1 - 1e-7)
        return np.log(p / (1 - p))

    def sigmoid(z):
        return 1 / (1 + np.exp(-z))

    def loss(z, y, t):
        p = np.clip(sigmoid(z / t), 1e-7, 1 - 1e-7)
        return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))

    z_dev = logit(pipeline.predict_proba(x_dev))
    temperature = np.array([
        min(np.arange(0.3, 3.0, 0.01), key=lambda t: loss(z_dev[:, i], y_dev[:, i], t))
        for i in range(len(LABELS))
    ])
    p_dev = sigmoid(z_dev / temperature)
    thresholds = [
        float(max(grid, key=lambda t: f1_score(y_dev[:, i], p_dev[:, i] >= t, zero_division=0)))
        for i in range(len(LABELS))
    ]

    raw_test = pipeline.predict_proba(x_test)
    p_test = sigmoid(logit(raw_test) / temperature)
    predicted = (p_test >= np.array(thresholds)).astype(int)
    per_label = f1_score(y_test, predicted, average=None, zero_division=0)
    before = [ece(y_test[:, i], raw_test[:, i]) for i in range(len(LABELS))]
    calibration = [ece(y_test[:, i], p_test[:, i]) for i in range(len(LABELS))]
    result = {
        "model": "tfidf-logreg",
        "split": "GoEmotions test",
        "n_train": len(x_train),
        "n_test": len(x_test),
        "macro_f1": round(float(per_label.mean()), 4),
        "mean_ece_before": round(float(np.mean(before)), 4),
        "mean_ece_after": round(float(np.mean(calibration)), 4),
        "per_label": {
            label: {"f1": round(float(f), 4), "ece": round(e, 4), "threshold": round(t, 2)}
            for label, f, e, t in zip(LABELS, per_label, calibration, thresholds)
        },
    }
    (ROOT / "ml" / "models").mkdir(exist_ok=True)
    joblib.dump(
        {"pipeline": pipeline, "labels": LABELS, "thresholds": thresholds,
         "temperature": temperature.tolist(),
         "version": "tfidf-logreg-1"},
        ROOT / "ml" / "models" / "baseline.joblib",
    )
    reports = ROOT / "ml" / "reports"
    reports.mkdir(exist_ok=True)
    (reports / "baseline.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
