"""Run Auradia without Docker: python run_local.py

Starts a private PostgreSQL (from the pgserver package) in the folder `localdb`, creates the
tables, loads the demo account the first time, then serves the API on port 8010.
"""

import base64
import os
import secrets
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.chdir(HERE)

env = HERE / ".env"
if not env.exists():
    env.write_text(
        f"MASTER_KEY={base64.b64encode(os.urandom(32)).decode()}\n"
        f"JWT_SECRET={secrets.token_urlsafe(48)}\n"
    )
    print("Wrote backend/.env with new secret keys. Keep it private.")

import pgserver  # noqa: E402

server = pgserver.get_server(HERE / "localdb", cleanup_mode=None)
if "auradia" not in server.psql("SELECT datname FROM pg_database;"):
    server.psql("CREATE DATABASE auradia;")
url = server.get_uri("auradia").replace("postgresql://", "postgresql+psycopg://", 1)
first_run = not (HERE / "localdb" / ".demo_loaded").exists()
os.environ.update(DATABASE_URL=url, REDIS_URL="redis://localhost:1/0")


def run(*args: str) -> None:
    subprocess.run([sys.executable, *args], check=True)


run("-m", "alembic", "upgrade", "head")
run("-m", "app.rag.search")
if first_run:
    run("-m", "app.demo")
    (HERE / "localdb" / ".demo_loaded").touch()
print("\nAuradia API on http://127.0.0.1:8010  (Ctrl+C to stop)\n")
run("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8010")
