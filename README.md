<div align="center">

<img src="auradia/docs/readme/banner.png" alt="Auradia app screens" width="100%">

# 🌙 Auradia

### *Your quiet space within* 💜

**A private, evidence-based emotional wellbeing journal.**
Check in with how you feel, see the patterns in your own days, and keep the good moments — with every entry encrypted and every insight backed by your own data.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React_18-TypeScript-61DAFB?logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL_16-pgvector-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-worker_queue-DC382D?logo=redis&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![PWA](https://img.shields.io/badge/PWA-installable-5A0FC8?logo=pwa&logoColor=white)
![Tests](https://img.shields.io/badge/tests-151_passing-brightgreen)

</div>

---

## ✨ What Auradia does

| | Feature | What you get |
|---|---|---|
| 🫧 | **Feeling check-ins** | Ten feelings, an intensity slider and an optional note, one tap from the **+** button |
| 🗺️ | **Emotional Map** | Week / month / 3-month views, feeling filters, top mood, average intensity, stability and a 14-day mood strip |
| 💡 | **Insights with evidence** | Trends, time-of-day, weekend and weekday patterns, recurring themes — each one opens the exact entries behind it |
| 🌊 | **Ripple Effects** | Describe something you're about to do and see its good and risky ripples, read as positive, mixed or negative |
| 🤖 | **Mood Coach** | A gentle guided chat that points you to the right tool — breathing, gratitude, a lesson |
| ✨ | **Nudges** | Small encouraging notes based on your recent check-ins and the time of day, with a full history |
| 🧘 | **Calm Zone** | Four breathing rhythms, 1–10 minute sessions and a soft background tone |
| 🌸 | **Gratitude Wall** | A colourful wall of good moments with totals, weekly count and streak |
| ⏳ | **Time Capsule** | Seal a letter, photo or voice note for your future self; open it on the day and write a reflection |
| 🎙️ | **Voice Journal** | Speak instead of typing, pick a feeling and see your voice-entry patterns |
| 📚 | **Short Lessons** | Bite-sized practices: breathing, naming feelings, grounding, winding down |
| 🧠 | **Memory ledger** | Auradia only remembers what you approve — and you can edit or delete it |
| 🆘 | **Help when it matters** | A safety check runs before anything else and shows real helplines (Tele-MANAS 14416, 112) |

🌅 The greeting and background follow your local time — *Good morning* to *Good night* — and the whole app has a glowing cursor, tap ripples and 3D card tilt.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    U(["👤 You<br/>browser or installed PWA"]):::user

    subgraph D["🐳 Docker Compose"]
        direction LR
        W["🌐 web<br/>nginx + React PWA<br/>port 8080"]:::web
        A["⚡ api<br/>FastAPI<br/>auth · entries · insights<br/>keepsakes · companion"]:::api
        K["⚙️ worker<br/>arq background jobs<br/>emotion model"]:::worker
        R[("📮 redis<br/>job queue")]:::store
        P[("🐘 postgres + pgvector<br/>encrypted entries<br/>resources & search")]:::store
    end

    M[["🧠 emotion model<br/>TF-IDF + LogReg"]]:::model

    U -- HTTPS --> W
    W -- "/api" --> A
    A -- "queue a job" --> R
    R --> K
    A <--> P
    K <--> P
    K -. loads .-> M

    classDef user fill:#fdf2f8,stroke:#ec4899,color:#831843
    classDef web fill:#ede9fe,stroke:#8b5cf6,color:#3b0764
    classDef api fill:#e0f2fe,stroke:#0ea5e9,color:#0c4a6e
    classDef worker fill:#dcfce7,stroke:#22c55e,color:#14532d
    classDef store fill:#fef9c3,stroke:#eab308,color:#713f12
    classDef model fill:#ffedd5,stroke:#f97316,color:#7c2d12
```

| Service | Job |
|---|---|
| 🌐 **web** | Serves the installable React PWA and forwards `/api` calls |
| ⚡ **api** | Accounts, consent, encryption, entries, insights, keepsakes, Ripple, Coach, nudges |
| ⚙️ **worker** | Tags emotions and topics in the background so saving stays instant |
| 🐘 **postgres** | Encrypted data, full-text and vector search over wellbeing resources |
| 📮 **redis** | Queue between the API and the worker |

---

## 🔐 What happens when you save an entry

```mermaid
sequenceDiagram
    autonumber
    actor You as 👤 You
    participant App as 📱 PWA
    participant API as ⚡ API
    participant Safe as 🛡️ Safety check
    participant DB as 🐘 Postgres
    participant Q as ⚙️ Worker

    You->>App: Pick a feeling + write a note
    App->>API: POST /entries
    API->>Safe: Check the text first
    alt Risk words found
        Safe-->>App: 🆘 Crisis screen with helplines
    end
    API->>API: 🔒 Encrypt with your own AES-256-GCM key
    API->>DB: Store ciphertext only
    API-->>App: ✅ Saved
    opt You turned on analysis
        API->>Q: Queue emotion tagging
        Q->>DB: Decrypt, tag emotions & topics, store tags
    end
    App->>API: Open Insights
    API-->>App: 📊 Patterns + the entries that prove them
```

🔑 **Privacy by design**
- 🔒 Every user has their own data key; journal text, gratitude notes and capsules are encrypted at rest
- ✅ Analysis, memory and outside AI are **off until you switch them on**
- 📤 One-click export of everything, and full account deletion
- 🙈 Journal text never goes into logs

---

## 🧠 The emotion model

<img src="auradia/docs/readme/model-results.png" alt="F1 per label for both models" width="90%">

| Model | Macro F1 | Calibration error (ECE) |
|---|---|---|
| 🔵 TF-IDF + logistic regression | **0.563** | 0.016 |
| 🟠 DistilRoBERTa, fine-tuned 3 epochs on Colab | **0.628** 🏆 | 0.013 |

Trained on the **GoEmotions** dataset, grouped into nine labels — *joy, affection, optimism/pride, sadness, anger, anxiety, curiosity/surprise, confusion, neutral* — with per-label thresholds and temperature scaling for well-calibrated confidence.

📏 **Other measurements** (full details in [`report.md`](auradia/ml/reports/report.md))
- 🛡️ Safety check: **56 / 56** risk phrases caught, **0** false alarms on 53 harmless ones
- 👀 Human review: **0 of 50** generated summaries contained an unsupported claim
- ⚡ Speed: insights in about **9 ms**, emotion tagging in about **5 ms** per entry

---

## 🗺️ How it was built

```mermaid
flowchart TD
    subgraph S1["🏗️ Foundation"]
        direction LR
        P0["🧭 0 · Plan"] --> P1["🔐 1 · Accounts,<br/>encryption, consent"] --> P2["🛡️ 2 · Safety check"] --> P3["🧠 3 · Emotion<br/>models"]
    end
    subgraph S2["✨ Intelligence"]
        direction LR
        P4["📈 4 · Patterns<br/>with evidence"] --> P5["🎨 5 · PWA<br/>interface"] --> P6["🔎 6 · Resource<br/>search"] --> P7["🎯 7 · Recommen-<br/>dations"]
    end
    subgraph S3["🚀 Ship"]
        direction LR
        P8["🧠 8 · Memory &<br/>reflection"] --> P9["📏 9 · Evaluation &<br/>human review"] --> P10["🐳 10 · Docker<br/>& CI"] --> P11["🎬 11 · Portfolio<br/>& demo"]
    end
    S1 ==> S2 ==> S3

    classDef a fill:#ede9fe,stroke:#8b5cf6,color:#3b0764
    classDef b fill:#fce7f3,stroke:#ec4899,color:#831843
    classDef c fill:#e0f2fe,stroke:#0ea5e9,color:#0c4a6e
    class P0,P1,P2,P3 a
    class P4,P5,P6,P7 b
    class P8,P9,P10,P11 c
```

---

## 🚀 Run it

### 🐳 With Docker
```bash
cd auradia
python make_env.py                 # creates .env with fresh secret keys
docker compose up -d --build
docker compose exec api python -m app.demo
```
Open **http://localhost:8080** 🎉

### 💻 Without Docker (Python 3.11–3.12 + Node)
```bash
# window 1
cd auradia/backend
pip install -r requirements.txt pgserver
python run_local.py                # starts a local database, loads the demo, serves the API

# window 2
cd auradia/frontend                # set the proxy in vite.config.ts to localhost:8010
npm install && npm run build && npm run preview
```
Open **http://localhost:4173** 🎉

🔑 **Demo account:** `demo@example.com` / `demo-password` — 90 days of made-up check-ins, gratitude notes, capsules and nudges.

---

## 📁 Project structure

```
auradia/
├── 🐍 backend/          FastAPI app
│   ├── app/api/         auth · entries · insights · keepsakes · companion · account
│   ├── app/safety/      safety rules (English + Hinglish)
│   ├── app/patterns/    pattern engine with evidence
│   ├── app/companion/   Ripple, Coach and nudge samples
│   ├── app/rag/         resource search
│   └── tests/           151 tests
├── ⚛️ frontend/         React + TypeScript PWA
├── 🧠 ml/               training, evaluation, reports
├── 📚 docs/             architecture, privacy, model card, security review
└── 🐳 docker-compose.yml
```

---

## 🛠️ Tech stack

**Backend** 🐍 Python · FastAPI · SQLAlchemy · Alembic · Argon2 · JWT · AES-256-GCM · arq
**Data** 🐘 PostgreSQL · pgvector · Redis
**ML** 🧠 scikit-learn · PyTorch · Hugging Face Transformers · GoEmotions
**Frontend** ⚛️ React 18 · TypeScript · Vite · React Router · Web Speech · MediaRecorder
**DevOps** 🐳 Docker Compose · nginx · GitHub Actions · pytest · Ruff · Playwright

---

## 🔭 Future work

- 🧠 **Ship DistilRoBERTa in the app** — it already scores 0.628 macro F1, ahead of the current 0.563 model
- 📓 **Journal-style evaluation** — a hand-labelled set of real journal sentences to measure the model where it's used
- 🔎 **Smarter resource search** — neural embeddings and reranking to lift Precision@3 towards 0.7
- 🗣️ **Hinglish and sarcasm** — training data for code-mixed and ironic writing
- ✍️ **Richer weekly reflections** — an optional language model behind the existing fact-checking verifier
- 📱 **Offline-first PWA** — write check-ins with no connection and sync later

---

<div align="center">

💜 Built by **Annie Darling Kanmani**

*Developed with AI-assisted coding (Claude).*
*Auradia is a wellbeing journal, not a medical or therapy service. In India, call Tele-MANAS **14416**, or **112** in an emergency.*

</div>
