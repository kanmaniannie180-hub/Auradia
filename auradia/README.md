# Auradia

A privacy-aware wellbeing journal that shows patterns over time and the entries behind each one.
It is a wellbeing tool: it does not diagnose, treat or counsel. For adults (18+).

**Origin:** the first UI prototype was generated with Base44. This rebuild was
written with Claude. It does not use Base44.

## Status

| Part | State |
| --- | --- |
| Accounts, per-user AES-256-GCM encryption, consent, export, delete | Working, tested |
| Safety check and crisis screen (English and Hinglish rules) | Working, tested |
| TF-IDF emotion baseline and background worker | Working |
| Trend, theme and activity patterns with evidence | Working, tested |
| DistilRoBERTa | Training script written, **not yet run** |
| 26 resources; text, vector and hybrid search | Working; accuracy below target, see below |
| Recommendations with feedback | Working, tested |
| Memory ledger (propose, approve, edit, delete) | Working, tested |
| Weekly reflection, LLM gateway and verifier | Working with templates; real LLM call **not yet tried** |
| Keyword topic detection from text | Working, tested |
| Rate limits, security review | Done; see `docs/security_review.md` |
| `make eval` report | Working; see `ml/reports/report.md` |
| Hand-labelled journal test set, review of 50 outputs | **Waiting for a person** |
| Docker run, CI run, deployment | **Not yet verified** |

Ripple Effects, the Coach and nudges are rule based: they match words against small sample
files in `backend/app/companion/`. They are not language models and can miss or misread things.

Home, Emotional Map, feeling check-ins with intensity, breathing, gratitude wall and time
capsules follow the screens of the Base44 prototype. Anonymous public sharing is left out.

## Screens (synthetic demo data)

<img src="docs/screenshots/home.png" width="260"> <img src="docs/screenshots/emotional-map.png" width="260"> <img src="docs/screenshots/insights.png" width="260"> <img src="docs/screenshots/evidence.png" width="260">

## Documents

`docs/architecture.md`, `docs/privacy.md`, `docs/model_card.md`, `docs/security_review.md`.

## Evaluate

    pip install -r backend/requirements-dev.txt
    # point DATABASE_URL at an empty database ending in _eval
    make eval

## Run

    python make_env.py
    pip install -r backend/requirements.txt
    python ml/train/train_baseline.py
    docker compose up --build

Open http://localhost:8080. For 90 days of synthetic demo data:

    docker compose exec api python -m app.demo

Then sign in as `demo@example.com` / `demo-password`. This is a public password: never run the
demo command on a deployment holding real data.

## Measured results (baseline, GoEmotions test split, 5,427 comments)

Macro F1 **0.563**, mean per-label calibration error **0.016** after temperature scaling. Source: `ml/reports/baseline.json`.

## Retrieval (30 queries, 26 resources)

| Method | Precision@3 |
| --- | --- |
| Full text | 0.400 |
| Vector (TF-IDF + SVD) | 0.378 |
| Hybrid (RRF) | 0.400 |

The target was 0.70. With these labels the best possible score is 0.622, because most queries have
only one or two relevant resources. Hybrid did not beat full text. The labels were written by Claude
and have not been reviewed. The vector method is not a neural embedding.
Source: `ml/reports/retrieval.json`. Recommendations use tag scoring, not this search.

To use an AI model for reflections, set `LLM_API_KEY` in `.env` and turn on the consent in Settings.

## Limitations

- Emotion labels are learned from English Reddit comments, not journals.
- The safety rules miss things. Their test phrases were written alongside the rules, so passing
  them says nothing about recall on real messages.
- No HTTPS is configured. Do not expose this publicly as it is.
- Names are not removed before an LLM call, only emails and phone numbers.
- Resource links came from web search results; open each one before relying on it.
- The verifier checks numbers, resource IDs and a word list. It cannot catch every false claim.
- Privacy-aware, not certified or legally compliant. The server can decrypt entries while running.
- Insights are computed on each request instead of stored, so deleted entries cannot linger.
