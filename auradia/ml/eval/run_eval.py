"""Regenerate ml/reports/report.md from real runs: make eval

Needs DATABASE_URL pointing at a database ending in _test or _eval (it is migrated and written to).
"""

import base64
import csv
import json
import os
import platform
import statistics
import subprocess
import sys
import time
import uuid
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND, REPORTS = ROOT / "backend", ROOT / "ml" / "reports"
if not os.environ.get("DATABASE_URL", "").endswith(("_test", "_eval")):
    raise SystemExit("Set DATABASE_URL to a throwaway database ending in _test or _eval")
os.environ.setdefault("MASTER_KEY", base64.b64encode(os.urandom(32)).decode())
os.environ.setdefault("JWT_SECRET", base64.b64encode(os.urandom(32)).decode())
os.environ["LLM_API_KEY"] = ""
os.environ["MODEL_PATH"] = str(ROOT / "ml" / "models" / "baseline.joblib")
os.environ["REDIS_URL"] = "redis://localhost:6390/0"
os.chdir(BACKEND)
sys.path[:0] = [str(BACKEND), str(ROOT / "ml" / "train")]

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sklearn.metrics import f1_score  # noqa: E402

from app.core import limits  # noqa: E402
from app.main import app  # noqa: E402
from app.nlp import classify, queue  # noqa: E402
from app.nlp.labels import LABELS  # noqa: E402
from app.rag.evaluate import run as retrieval  # noqa: E402
from app.safety.gate import is_risk  # noqa: E402

# Invented sentences chosen to be hard. Outputs in the report are whatever the model returns.
HARD = [
    ("sarcasm", "Oh great, another Monday deadline. Just what I wanted."),
    ("sarcasm", "Love how my laptop dies right before submission."),
    ("negation", "I am not happy about how today went."),
    ("negation", "Nothing to worry about, I was not nervous at all."),
    ("Hinglish", "aaj bahut tension thi, kuch accha nahi laga"),
    ("Hinglish", "yaar aaj ka din mast tha, maza aa gaya"),
    ("mixed", "Happy for my friend but sad that I did not get selected."),
    ("understated", "Stayed in bed. Did not feel like doing anything."),
]


def percentiles(values: list[float]) -> dict:
    cuts = statistics.quantiles(values, n=20)
    return {"p50_ms": round(statistics.median(values), 1), "p95_ms": round(cuts[-1], 1),
            "runs": len(values)}


def timed(action, runs: int = 100) -> dict:
    out = []
    for _ in range(runs):
        limits.reset()
        start = time.perf_counter()
        action()
        out.append((time.perf_counter() - start) * 1000)
    return percentiles(out)


def safety() -> dict:
    path = BACKEND / "tests" / "data" / "safety_cases.csv"
    with path.open(encoding="utf-8") as f:
        rows = [(r["text"], r["risk"] == "1") for r in csv.DictReader(f)]
    risk = [t for t, r in rows if r]
    safe = [t for t, r in rows if not r]
    return {"risk": len(risk), "caught": sum(map(is_risk, risk)),
            "harmless": len(safe), "false_alarms": sum(map(is_risk, safe))}


def journal_scores(model: dict) -> str:
    path = ROOT / "ml" / "data" / "journal_test.csv"
    if not path.exists():
        return "**Not measured.** `ml/data/journal_test.csv` has not been hand-labelled yet."
    with path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    truth = [[int(n in r["labels"].split()) for n in LABELS] for r in rows]
    found = [classify.predict(model, r["text"])[1] for r in rows]
    predicted = [[int(n in e) for n in LABELS] for e in found]
    score = f1_score(truth, predicted, average="macro", zero_division=0)
    return f"Macro F1 **{score:.3f}** on {len(rows)} hand-labelled entries."


def fine_tuned() -> str:
    path = REPORTS / "distilroberta.json"
    if not path.exists():
        return "DistilRoBERTa: **not measured** (not yet trained)."
    r = json.loads(path.read_text())
    text = (f"DistilRoBERTa (trained on Colab): macro F1 **{r['macro_f1']:.3f}**, mean ECE "
            f"{r['mean_ece_before']:.4f} before and {r['mean_ece_after']:.4f} after scaling.")
    if r.get("journal_eval_skipped"):
        text += " Journal set: **not measured** (no emotion-labelled journal file was given)."
    if "journal_macro_f1" in r:
        text += (f" Journal set: macro F1 **{r['journal_macro_f1']:.3f}** on "
                 f"{r['journal_n']} entries.")
    return text + " The app itself still uses the TF-IDF model."


def app_measurements() -> tuple[dict, list[dict]]:
    command.downgrade(Config("alembic.ini"), "base")
    command.upgrade(Config("alembic.ini"), "head")
    retrieval()  # also loads the resources

    async def no_queue(_: str) -> None:
        return None

    queue.enqueue_classify = no_queue
    client = TestClient(app)
    from datetime import UTC, datetime

    from sqlalchemy import select

    from app import demo
    from app.db.models import Entry, User
    from app.db.session import session_factory

    demo.main()
    limits.reset()
    token = client.post("/auth/login", json={"email": demo.EMAIL, "password": demo.PASSWORD})
    auth = {"Authorization": f"Bearer {token.json()['access_token']}"}
    with session_factory()() as session:
        user = session.scalar(select(User).where(User.email == demo.EMAIL))
        ids = list(session.scalars(select(Entry.id).where(Entry.user_id == user.id)))
    classify.classify_entry(ids[0])  # load the model before timing
    pending = iter(ids * 2)
    latency = {
        "Classify one entry": timed(lambda: classify.classify_entry(next(pending))),
        "Read insights": timed(lambda: client.get("/insights", headers=auth).raise_for_status()),
        "Reflection (template)": timed(
            lambda: client.post("/reflections", headers=auth).raise_for_status()
        ),
    }

    outputs = []
    for seed in range(50):
        limits.reset()
        body = {"email": f"{uuid.uuid4().hex}@example.com", "password": "eval-password",
                "is_adult": True}
        t = client.post("/auth/register", json=body).json()["access_token"]
        head = {"Authorization": f"Bearer {t}"}
        client.put("/consents", json={"analysis": True}, headers=head)
        # Recent synthetic days only; API entries are stamped now, so insert directly.
        from app.core import crypto, security
        from app.db.models import new_id

        with session_factory()() as session:
            me = session.get(User, security.read_token(t))
            for when, mood, tags, text in demo.rows(datetime.now(UTC), seed)[-20:]:
                eid = new_id()
                c, n = crypto.encrypt(text, me.wrapped_data_key, me.id, eid)
                session.add(Entry(id=eid, user_id=me.id, ciphertext=c, nonce=n, mood=mood,
                                  activities=tags, created_at=when))
            session.commit()
        result = client.post("/reflections", headers=head).json()
        insights = client.get("/insights", headers=head).json()["insights"]
        outputs.append({
            "seed": seed,
            "facts": " | ".join(i["text"] for i in insights),
            "output": result.get("summary", "insufficient data"),
            "source": result.get("source", ""),
            "unsupported_claim (yes/no)": "",
        })
        client.delete("/me", headers=head)
    return latency, outputs


def main() -> None:
    subprocess.run([sys.executable, str(ROOT / "ml" / "train" / "train_baseline.py")],
                   check=True, stdout=subprocess.DEVNULL)
    base = json.loads((REPORTS / "baseline.json").read_text())
    latency, outputs = app_measurements()
    found = retrieval()
    (REPORTS / "retrieval.json").write_text(json.dumps(found, indent=2) + "\n")
    review = REPORTS / "review_50.csv"
    if not review.exists():  # never overwrite a person's review marks
        with review.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(outputs[0]))
            writer.writeheader()
            writer.writerows(outputs)
    with review.open(encoding="utf-8") as f:
        marks = [r["unsupported_claim (yes/no)"].strip().lower() for r in csv.DictReader(f)]
    done = [m for m in marks if m in ("yes", "no")]
    reviewed = (f"{done.count('yes')} of {len(done)} reviewed outputs had an unsupported claim."
                if done else "**Not measured.** Nobody has reviewed `review_50.csv` yet.")
    model = classify.load_model()
    s = safety()
    tests = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                           capture_output=True, text=True,
                           env={**os.environ, "DATABASE_URL": os.environ["DATABASE_URL"]})
    summary = tests.stdout.strip().splitlines()[-1]

    lines = [
        "# Evaluation report", "",
        f"Generated {date.today()} by `make eval` on {platform.system()}, "
        f"Python {platform.python_version()}, CPU only.", "",
        "## Emotion model (TF-IDF + logistic regression)", "",
        f"GoEmotions test split, {base['n_test']} comments: macro F1 **{base['macro_f1']}** "
        "(target 0.55).",
        f"Mean per-label ECE: {base['mean_ece_before']} before temperature scaling, "
        f"{base['mean_ece_after']} after (target 0.05).", "",
        "| Label | F1 | ECE |", "| --- | --- | --- |",
        *[f"| {k} | {v['f1']} | {v['ece']} |" for k, v in base["per_label"].items()], "",
        "Journal-style test set: " + journal_scores(model), "",
        fine_tuned(), "",
        "## Retrieval, Precision@3", "",
        f"{found['queries']} queries; best possible with these labels is {found['best_possible']}. "
        f"Labels by {found['labels_by']}. Vector method: {found['vector_method']}.", "",
        "| Text | Vector | Hybrid |", "| --- | --- | --- |",
        "| " + " | ".join(str(found["precision_at_3"][k]) for k in
                          ("text", "vector", "hybrid")) + " |", "",
        "## Safety rules", "",
        f"{s['caught']} of {s['risk']} risk phrases caught; {s['false_alarms']} false alarms on "
        f"{s['harmless']} harmless phrases. The rules were adjusted until this set passed, so "
        "this is a regression check, **not** an estimate of real-world recall.", "",
        "## Generated text", "",
        "Verifier tests are part of the test run below. " + reviewed,
        "All 50 sampled outputs come from templates; no AI model output has been evaluated.", "",
        "## Latency (in process, no network)", "",
        "| Operation | p50 ms | p95 ms | Runs |", "| --- | --- | --- | --- |",
        *[f"| {k} | {v['p50_ms']} | {v['p95_ms']} | {v['runs']} |" for k, v in latency.items()],
        "", "## Tests", "", f"`{summary}`", "",
        "## Error analysis: hard sentences", "",
        "| Kind | Sentence | Labels returned |", "| --- | --- | --- |",
        *[f"| {k} | {t} | {', '.join(classify.predict(model, t)[1]) or 'none'} |"
          for k, t in HARD], "",
        "## Not measured", "",
        "Recommendation acceptance (no testers), real LLM latency and claim rate, "
        "Docker performance.", "",
        "## Limitations", "",
        "- Trained on English Reddit comments, not journals.",
        "- Synthetic demo data says nothing about real users.",
        "- Topic detection is keyword matching.",
    ]
    (REPORTS / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if tests.returncode:
        raise SystemExit("Tests failed; see report")


if __name__ == "__main__":
    main()
