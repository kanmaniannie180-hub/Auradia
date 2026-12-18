# Auradia

Privacy-aware wellbeing pattern app. Not therapy, no diagnosis.

Stack: Python 3.11, FastAPI, SQLAlchemy, Alembic, Postgres+pgvector,
Redis+arq, React+TypeScript+Vite PWA, Docker, pytest.

Rules

- Safety gate runs before any model or LLM call.
- Never log journal text. Encrypt it at rest.
- Check consent before analysis, memory or external LLM calls.
- Statistics are computed in code. The LLM only words them.
- Every insight stores evidence_entry_ids, n and window.
- No causal or diagnostic language.
- Every query is scoped by user_id.
- Type hints, small modules, tests with each feature.
- Ask before adding a dependency. Do not add features not requested.
