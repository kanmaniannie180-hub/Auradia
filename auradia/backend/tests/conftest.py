import base64
import os
import uuid

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://auradia:auradia@localhost:5432/auradia_test"
)
os.environ.setdefault("MASTER_KEY", base64.b64encode(os.urandom(32)).decode())
os.environ.setdefault("JWT_SECRET", base64.b64encode(os.urandom(32)).decode())
os.environ["REDIS_URL"] = "redis://localhost:6390/0"

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient

from alembic import command
from app.core import limits
from app.main import app
from app.nlp import queue
from app.rag import search


@pytest.fixture(scope="session", autouse=True)
def database():
    if not os.environ["DATABASE_URL"].endswith(("_test", "_eval")):
        raise RuntimeError("Refusing to run tests on a database not ending in _test or _eval")
    config = Config("alembic.ini")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    search.ingest()


@pytest.fixture
def queued(monkeypatch):
    jobs: list[str] = []

    async def fake(entry_id: str) -> None:
        jobs.append(entry_id)

    monkeypatch.setattr(queue, "enqueue_classify", fake)
    return jobs


@pytest.fixture
def client(queued):
    limits.reset()
    return TestClient(app)


@pytest.fixture
def make_user(client):
    def make() -> dict[str, str]:
        body = {"email": f"{uuid.uuid4().hex}@example.com", "password": "correct horse",
                "is_adult": True}
        token = client.post("/auth/register", json=body).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return make
