# Architecture

```mermaid
flowchart LR
  UI[React PWA] --> API[FastAPI]
  API --> Safety[Safety rules]
  Safety -->|no risk| Save[Encrypt and save]
  Safety -->|risk| Help[Save, show help numbers, skip analysis]
  Save --> DB[(Postgres + pgvector)]
  Save --> Queue[Redis] --> Worker[Topics and emotions] --> DB
  DB --> Patterns[Pattern functions] --> UI
  Patterns --> Gate[LLM gateway: consent, redact, verify] --> UI
```

**Write path:** entry, safety check, encrypt, save, then a background job (only with consent).

**Read path:** patterns are computed from the current rows on every request, then optionally
worded by an LLM. A template is used if there is no key or consent, the call fails, or the
verifier rejects the draft.

## Decisions

- Insights are computed on read, so deleted entries cannot linger. Cost: repeated work.
- No LangGraph: reflection is four plain functions.
- Memory suggestions are not stored until approved.
- The vector search uses TF-IDF + SVD until a neural embedding is added.
