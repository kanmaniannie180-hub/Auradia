"""Write a .env with fresh random secrets. Run once: python make_env.py"""

import base64
import os
import secrets
from pathlib import Path

path = Path(".env")
if path.exists():
    raise SystemExit(".env already exists; not overwriting your keys")
path.write_text(
    f"POSTGRES_PASSWORD={secrets.token_hex(16)}\n"
    f"MASTER_KEY={base64.b64encode(os.urandom(32)).decode()}\n"
    f"JWT_SECRET={secrets.token_urlsafe(48)}\n"
)
path.chmod(0o600)
print("Wrote .env")
